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
        "openai_agents",
    ) or not callable(factory):
        raise ValueError("Supply a zero-argument factory and a supported adapter name.")

    if framework == "pydantic_ai_stream":

        async def stream(prompt):
            # Pydantic AI opens a task-scoped context. LangChain may advance
            # successive chunks from different tasks, so keep one producer.
            chunks = asyncio.Queue(maxsize=8)

            async def produce():
                async with factory().run_stream(prompt) as result:
                    async for chunk in result.stream_text(delta=True, debounce_by=None):
                        if not isinstance(chunk, str):
                            raise TypeError("Expected text deltas from Pydantic AI.")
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
