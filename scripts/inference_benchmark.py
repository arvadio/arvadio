"""Serial loopback comparison with real CPU inference. See the benchmark guide."""

import argparse
import hashlib
import json
import os
import socket
import threading
import time
from contextlib import ExitStack, contextmanager
from pathlib import Path

os.environ["GRADIO_ANALYTICS_ENABLED"] = "False"
import gradio as gr
import httpx
import numpy as np
import onnxruntime as ort
import uvicorn
from fastapi import FastAPI
from fastapi.responses import StreamingResponse
from tokenizers import Tokenizer

import arvadio

QUESTIONS = [
    "How can I reset my password?",
    "What is 12 times 4?",
    "Summarize this note: Order 24 was delivered on Monday, two days late.",
    "Translate good morning into French.",
    "Name two uses for a spreadsheet.",
    "Write one sentence about a river.",
]


def load_model(folder, *, max_tokens=32):
    for name, digest in [
        (
            "model_q4.onnx",
            "933577110303a2964096d19b6f15d3b4639bef7f99481ac0b61d9f3ad72f392a",
        ),
        (
            "tokenizer.json",
            "9ca9acddb6525a194ec8ac7a87f24fbba7232a9a15ffa1af0c1224fcd888e47c",
        ),
    ]:
        if hashlib.sha256((folder / name).read_bytes()).hexdigest() != digest:
            raise ValueError(f"Unexpected model asset {name}")
    tok = Tokenizer.from_file(str(folder / "tokenizer.json"))
    opts = ort.SessionOptions()
    opts.intra_op_num_threads = 2
    opts.inter_op_num_threads = 1
    session = ort.InferenceSession(
        str(folder / "model_q4.onnx"),
        sess_options=opts,
        providers=["CPUExecutionProvider"],
    )

    def generate(prompt):
        messages = (
            prompt
            if isinstance(prompt, list)
            else [{"role": "user", "content": prompt}]
        )
        prefix = (
            "".join(
                f"<|im_start|>{m['role']}\n{m['content']}<|im_end|>\n" for m in messages
            )
            + "<|im_start|>assistant\n"
        )
        tokens = tok.encode(prefix).ids
        past = {
            i.name: np.empty((1, 3, 0, 64), np.float32)
            for i in session.get_inputs()[3:]
        }
        previous = ""
        output = []
        pos = 0
        for _ in range(max_tokens):
            end = pos + len(tokens)
            logits, *cache = session.run(
                None,
                dict(
                    input_ids=np.array([tokens], np.int64),
                    attention_mask=np.ones((1, end), np.int64),
                    position_ids=np.arange(pos, end, dtype=np.int64)[None, :],
                    **past,
                ),
            )
            token = int(logits[0, -1].argmax())
            if token == tok.token_to_id("<|im_end|>"):
                break
            output.append(token)
            current = tok.decode(output).rstrip("�")
            if current != previous:
                yield current[len(previous) :]
                previous = current
            past = dict(zip(past, cache, strict=True))
            tokens = [token]
            pos = end

    return generate


@contextmanager
def serve(app):
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        server = uvicorn.Server(uvicorn.Config(app, log_level="error"))
        thread = threading.Thread(
            target=server.run, kwargs={"sockets": [sock]}, daemon=True
        )
        thread.start()
        try:
            for _ in range(300):
                if server.started:
                    break
                time.sleep(0.05)
            else:
                raise RuntimeError("Server did not start")
            with httpx.Client(
                base_url=f"http://127.0.0.1:{sock.getsockname()[1]}",
                timeout=90,
                trust_env=False,
            ) as client:
                yield client
        finally:
            server.should_exit = True
            thread.join(10)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    parser.add_argument("--rounds", type=int, default=3)
    parser.add_argument("--output", type=Path, default=Path("inference.jsonl"))
    args = parser.parse_args()
    generate = load_model(args.folder)

    def cumulative(prompt):
        text = ""
        for chunk in generate(prompt):
            text += chunk
            yield text

    demo = gr.Interface(
        cumulative,
        inputs="text",
        outputs="text",
        api_name="answer",
        flagging_mode="never",
    )
    baseline = FastAPI()

    @baseline.post("/answer")
    def answer(data: dict):
        return StreamingResponse(generate(data["prompt"]), media_type="text/plain")

    with ExitStack() as stack:
        api = stack.enter_context(serve(baseline))
        chat = stack.enter_context(
            serve(arvadio.create_app(generate, requests_per_minute=1000))
        )
        chat.headers["X-Arvadio"] = "1"
        ui = stack.enter_context(serve(gr.mount_gradio_app(FastAPI(), demo, path="/")))

        def arv(prompt):
            tid = chat.post("/api/chats").raise_for_status().json()["id"]
            run = (
                chat.post(
                    "/api/run", json={"id": tid, "prompt": prompt, "execution": ""}
                )
                .raise_for_status()
                .json()
            )
            events = chat.get(
                "/api/events", params={"id": tid, **run}
            ).raise_for_status()
            if '"done":true' not in events.text:
                raise ValueError("No terminal event")
            result = chat.get("/api/chat", params={"id": tid}).raise_for_status().json()
            if result["status"] != "completed":
                raise ValueError(result["status"])
            return result["history"][-1][1]

        def gradio(prompt):
            key = (
                ui.post("/gradio_api/call/answer", json={"data": [prompt]})
                .raise_for_status()
                .json()["event_id"]
            )
            data = ui.get("/gradio_api/call/answer/" + key).raise_for_status().text
            return json.loads(
                data.split("event: complete")[-1].split("data: ", 1)[1].splitlines()[0]
            )[0]

        methods = [
            ("Arvadio", arv),
            (
                "FastAPI",
                lambda p: (
                    api.post("/answer", json={"prompt": p}).raise_for_status().text
                ),
            ),
            ("Gradio", gradio),
        ]
        with args.output.open("w") as out:
            failures = 0
            for i, prompt in enumerate(["Say hello."] + QUESTIONS * args.rounds):
                reference = None
                for name, fn in methods[i % 3 :] + methods[: i % 3]:
                    start = time.perf_counter()
                    try:
                        text = fn(prompt).strip()
                        if not text or (reference is not None and text != reference):
                            raise ValueError(
                                f"Response mismatch: {text!r} vs {reference!r}"
                            )
                        reference = text
                        result = {"text": text}
                    except (ValueError, KeyError, IndexError, httpx.HTTPError) as exc:
                        failures += 1
                        result = {"error": str(exc)}
                    row = dict(
                        method=name,
                        trial=i,
                        ms=round(1000 * (time.perf_counter() - start), 2),
                        prompt=prompt,
                        **result,
                    )
                    print(json.dumps(row), file=out, flush=True)
                    print(name, i, row["ms"], row.get("error", ""), flush=True)
            if failures:
                raise RuntimeError(f"{failures} failed checks")


if __name__ == "__main__":
    main()
