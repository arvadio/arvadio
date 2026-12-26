"""Per-turn agent factories avoid sharing mutable conversation state."""

import asyncio
from inspect import isawaitable


def adapt(factory, framework):
    if framework not in (
        "crewai",
        "autogen",
        "pydantic_ai",
        "pydantic_ai_stream",
        "llama_index",
        "llama_index_stream",
        "openai_agents_stream",
        "openai_agents",
    ) or not callable(factory):
        raise ValueError("Supply a zero-argument factory and a supported adapter name.")

    if framework.endswith("_stream"):

        async def stream(prompt):
            # Pydantic AI opens a task-scoped context. LangChain may advance
            # successive chunks from different tasks, so keep one producer.
            chunks = asyncio.Queue(maxsize=8)

            async def produce():
                async for chunk in native_text(factory(), framework, prompt):
                    if not isinstance(chunk, str):
                        raise TypeError("The streaming adapter expects text deltas.")
                    if chunk:
                        await chunks.put(chunk)

            producer = asyncio.create_task(produce())
            pending = None
            try:
                while True:
                    if producer.done() and chunks.empty():
                        await producer
                        return
                    pending = asyncio.create_task(chunks.get())
                    await asyncio.wait(
                        (producer, pending), return_when=asyncio.FIRST_COMPLETED
                    )
                    if pending.done():
                        yield pending.result()
                    elif chunks.empty():
                        await producer
                        return
                    else:
                        yield await pending
            finally:
                producer.cancel()
                if pending is not None:
                    pending.cancel()
                    await asyncio.gather(pending, return_exceptions=True)
                await asyncio.gather(producer, return_exceptions=True)

        return stream

    async def invoke(prompt):
        agent = factory()
        if framework == "crewai":
            response = await agent.kickoff_async(inputs={"prompt": prompt})
            text = response.raw
        elif framework == "autogen":
            response = await agent.run(task=prompt)
            text = response.messages[-1].content
        elif framework == "llama_index":
            response = await agent.aquery(prompt)
            text = response.response
        elif framework == "openai_agents":
            from agents import Runner

            response = await Runner.run(agent, input=prompt)
            text = response.final_output
        else:
            response = agent.run(prompt)
            if isawaitable(response):
                response = await response
            text = response.output
        if not isinstance(text, str):
            raise TypeError(
                "The adapter expects a text result. Map structured fields in a Python callable."
            )
        return text

    return invoke


async def native_text(agent, framework, prompt):
    """Consume each SDK once. Never split final answers into synthetic tokens."""
    if framework == "llama_index_stream":
        result = await agent.aquery(prompt)
        if hasattr(result, "async_response_gen"):
            async for chunk in result.async_response_gen():
                yield chunk
        else:
            yield result.response
    elif framework == "openai_agents_stream":
        from agents import Runner

        result = Runner.run_streamed(agent, input=prompt)
        emitted = False
        try:
            async for event in result.stream_events():
                if (
                    event.type == "raw_response_event"
                    and event.data.type
                    in {"response.output_text.delta", "response.refusal.delta"}
                    and event.data.delta
                ):
                    emitted = True
                    yield event.data.delta
            if not emitted:
                yield result.final_output
        finally:
            if not result.is_complete:
                result.cancel()
    else:
        async with agent.run_stream(prompt) as result:
            async for chunk in result.stream_text(delta=True, debounce_by=None):
                yield chunk
