"""Exercise actual SDK runners with in-process models, without provider accounts."""

import pytest
from fastapi.testclient import TestClient

import arvadio


def chat(factory, adapter):
    instances = []

    def build():
        value = factory()
        instances.append(value)
        return value

    app = arvadio.serve(build, adapter=adapter, asgi=True)
    with TestClient(app, headers={"X-Arvadio": "1"}) as client:
        tid = client.post("/api/chats").json()["id"]
        previous = ""
        history = []
        for prompt in ("hello", "Check the second entry"):
            response = client.post(
                "/api/run", json={"id": tid, "execution": previous, "prompt": prompt}
            )
            assert response.is_success
            stream = client.get("/api/events", params={"id": tid, **response.json()})
            assert '"done":true' in stream.text
            chat = client.get("/api/chat", params={"id": tid}).json()
            assert chat["status"] == "completed", chat
            assert chat["execution"] and previous != chat["execution"]
            previous = chat["execution"]
            answer = chat["history"][-1][1]
            assert answer
            history.extend([["user", prompt], ["assistant", answer]])
            assert chat["history"] == history
        assert len(instances) == 2 and instances[0] is not instances[1]
        return history[1][1]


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


@pytest.mark.parametrize("mode", ["llama_index", "llama_index_stream"])
def test_llama_index(mode):
    pytest.importorskip("llama_index.core")
    from llama_index.core import Document, SummaryIndex
    from llama_index.core.llms import MockLLM

    def build():
        return SummaryIndex.from_documents(
            [Document(text="orange crate")]
        ).as_query_engine(llm=MockLLM(), streaming=mode.endswith("_stream"))

    assert "orange crate" in chat(build, mode)


@pytest.mark.parametrize("mode", ["openai_agents", "openai_agents_stream"])
def test_openai_agents(mode):
    pytest.importorskip("agents")
    from agents import Agent, Model, ModelResponse, Usage, set_tracing_disabled
    from openai.types.responses import ResponseOutputMessage, ResponseOutputText

    set_tracing_disabled(True)

    observed_inputs = []

    class Local(Model):
        async def get_response(self, *args, **kwargs):
            observed_inputs.append(kwargs["input"] if "input" in kwargs else args[1])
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
            from openai.types.responses import (
                Response,
                ResponseCompletedEvent,
                ResponseTextDeltaEvent,
            )

            raw = await self.get_response(*args, **kwargs)
            for i, word in enumerate(["record ", "found"]):
                yield ResponseTextDeltaEvent(
                    type="response.output_text.delta",
                    item_id="msg_fixture",
                    content_index=0,
                    delta=word,
                    output_index=0,
                    logprobs=[],
                    sequence_number=i,
                )
            yield ResponseCompletedEvent(
                type="response.completed",
                sequence_number=2,
                response=Response.model_construct(
                    id="response-test",
                    output=raw.output,
                    usage=None,
                    model="fixture",
                    status="completed",
                ),
            )

    assert chat(lambda: Agent(name="Lookup", model=Local()), mode) == "record found"

    assert len(observed_inputs) == 2
    assert "hello" in str(observed_inputs[0])
    assert "Check the second entry" in str(observed_inputs[1])
    assert "hello" not in str(observed_inputs[1])
    assert "record found" not in str(observed_inputs[1])


@pytest.mark.parametrize("provider_stream", [False, True])
@pytest.mark.parametrize("server_stream", [False, True])
@pytest.mark.parametrize("wrapped", [False, True])
def test_groq_ui_rejection_retries_only_model(provider_stream, server_stream, wrapped):
    import json

    import httpx

    pytest.importorskip("langchain_groq")
    from langchain_groq import ChatGroq
    from langgraph.graph import START, MessagesState, StateGraph

    requests = []
    calls = []

    def respond(request):
        body = json.loads(request.content)
        requests.append(body)
        if "tools" in body:
            assert "schema_version" not in json.dumps(body["tools"])
            if body.get("stream"):
                event = {
                    "error": {
                        "status_code": 400,
                        "code": "tool_use_failed",
                        "message": "Tool call validation failed for render_ui /spec missing properties: schema_version",
                        "failed_generation": "private-value",
                    }
                }
                return httpx.Response(
                    200,
                    text="data: " + json.dumps(event) + "\n\n",
                    headers={"Content-Type": "text/event-stream"},
                )
            return httpx.Response(
                400,
                json={
                    "error": {
                        "code": "tool_use_failed",
                        "type": "invalid_request_error",
                        "message": "Failed to call a function. Please adjust your prompt.",
                        "failed_generation": "private-value",
                    }
                },
            )
        payload = {
            "id": "chatcmpl-test",
            "created": 1,
            "model": body["model"],
            "object": "chat.completion",
            "choices": [
                {
                    "index": 0,
                    "message": {"role": "assistant", "content": "A text answer."},
                    "finish_reason": "stop",
                }
            ],
        }
        if body.get("stream"):
            payload["object"] = "chat.completion.chunk"
            item = payload["choices"][0]
            item["delta"] = item.pop("message")
            return httpx.Response(
                200,
                text="data: " + json.dumps(payload) + "\n\ndata: [DONE]\n\n",
                headers={"Content-Type": "text/event-stream"},
            )
        return httpx.Response(200, json=payload)

    with httpx.Client(transport=httpx.MockTransport(respond)) as http:
        model = ChatGroq(
            model="openai/gpt-oss-20b",
            api_key="offline",
            http_client=http,
            max_retries=0,
            streaming=provider_stream,
        )

        def node(state):
            calls.append(1)
            return {"messages": [arvadio.ui(model).invoke(state["messages"])]}

        graph = (
            StateGraph(MessagesState)
            .add_node("chat", node)
            .add_edge(START, "chat")
            .compile()
        )
        app = arvadio.create_app(
            graph if wrapped else model,
            generative_ui=arvadio.Display(mode="components", retry_without_ui=True),
            stream=server_stream,
        )
        with TestClient(
            app, headers={"X-Arvadio": "1", "X-Arvadio-UI": "1.0"}
        ) as client:
            tid = client.post("/api/chats").json()["id"]
            response = client.post(
                "/api/run",
                json={"id": tid, "execution": "", "prompt": "loan calculator"},
            )
            client.get(
                "/api/events", params={"id": tid, **response.json()}
            ).raise_for_status()
            row = client.get("/api/chat", params={"id": tid}).json()
            assert row["status"] == "completed", row
            assert row["history"][-1] == ["assistant", "A text answer."]
            assert "UI01" in json.dumps(row["events"])
            assert "private-value" not in json.dumps(row)
            assert calls == ([1] if wrapped else [])
            assert [bool(body.get("tools")) for body in requests] == [True, False]
            assert [body["messages"] for body in requests] == [
                [{"role": "user", "content": "loan calculator"}]
            ] * 2
