"""Per-turn agent factories avoid sharing mutable conversation state."""

from inspect import isawaitable


def adapt(factory, framework):
    if framework not in ("crewai", "autogen", "pydantic_ai") or not callable(factory):
        raise ValueError(
            "Supply a zero-argument factory and adapter='crewai', 'autogen' or 'pydantic_ai'."
        )

    async def invoke(prompt):
        agent = factory()
        if framework == "crewai":
            response = await agent.kickoff_async(inputs={"prompt": prompt})
            text = response.raw
        elif framework == "autogen":
            response = await agent.run(task=prompt)
            text = response.messages[-1].content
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
