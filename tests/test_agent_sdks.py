"""Exercise actual SDK runners with in-process models, without provider accounts."""

import pytest
from fastapi.testclient import TestClient

import arvadio


def chat(factory, adapter):
    app = arvadio.serve(factory, adapter=adapter, asgi=True)
    with TestClient(app, headers={"X-Arvadio": "1"}) as client:
        tid = client.post("/api/chats").json()["id"]
        response = client.post(
            "/api/run", json={"id": tid, "execution": "", "prompt": "hello"}
        )
        assert response.is_success
        stream = client.get("/api/events", params={"id": tid, **response.json()})
        assert '"done":true' in stream.text
        chat = client.get("/api/chat", params={"id": tid}).json()
        assert chat["status"] == "completed", chat
        return chat["history"][-1][1]


@pytest.mark.parametrize("mode", ["pydantic_ai", "pydantic_ai_stream"])
def test_pydantic(mode):
    pytest.importorskip("pydantic_ai")
    from pydantic_ai import Agent
    from pydantic_ai.models.test import TestModel

    assert (
        chat(
            lambda: Agent(TestModel(custom_output_text="several words of output")), mode
        )
        == "several words of output"
    )


def test_llama_index():
    pytest.importorskip("llama_index.core")
    from llama_index.core import Document, SummaryIndex
    from llama_index.core.llms import MockLLM

    def build():
        return SummaryIndex.from_documents(
            [Document(text="orange crate")]
        ).as_query_engine(llm=MockLLM())

    assert "orange crate" in chat(build, "llama_index")


def test_openai_agents():
    pytest.importorskip("agents")
    from agents import Agent, Model, ModelResponse, Usage, set_tracing_disabled
    from openai.types.responses import ResponseOutputMessage, ResponseOutputText

    set_tracing_disabled(True)

    class Local(Model):
        async def get_response(self, *args, **kwargs):
            return ModelResponse(
                output=[
                    ResponseOutputMessage(
                        id="msg_fixture",
                        type="message",
                        role="assistant",
                        status="completed",
                        content=[
                            ResponseOutputText(
                                type="output_text", text="record found", annotations=[]
                            )
                        ],
                    )
                ],
                usage=Usage(),
                response_id=None,
            )

        async def stream_response(self, *args, **kwargs):
            raise NotImplementedError

    assert (
        chat(lambda: Agent(name="Lookup", model=Local()), "openai_agents")
        == "record found"
    )
