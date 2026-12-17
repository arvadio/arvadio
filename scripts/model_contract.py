"""Exploratory, CPU-only Qwen3 display selection experiment using synthetic data."""

import json
import re
import sys
import time
from hashlib import sha256
from pathlib import Path

import numpy as np
import onnxruntime as ort
from jinja2.sandbox import SandboxedEnvironment
from langchain_core.messages import AIMessage
from tokenizers import Tokenizer

from arvadio._ui.capabilities import Registry
from arvadio._ui.model import definitions, instructions, relevant, select, surface

CASES = [
    ("text", "Say hello in one sentence."),
    ("chart", "Plot a bar chart of orders. Mon 12, Tue 18."),
    ("table", "Make a table of stock. SKU A has 12, B has 18."),
    ("form", "Create a form with required city and optional delivery date."),
    ("chart", "Gráfico de pedidos por día. Lunes 12, martes 18."),
    ("text", "What is the capital of France?"),
    ("chart", "Draw a line chart with day Mon 12, Tue 18 orders."),
    ("table", "Show a table with columns day and orders. Mon 12, Tue 18."),
    ("form", "Make an interactive form for an event with a name and a date."),
    ("text", "Explain why the sky looks blue in one sentence."),
]


def main(folder, variant, extended=False):
    weights = {
        "0.6B": "d43d836fc5e240df9013733ccd214972c5d21bd9ec47e574e4f1e359cf90aed0",
        "1.7B": "3763020b62164be3d9c31dc6b15aa042052f5a9da846e991f6c45e0f1a6dced7",
    }
    size = "1.7B" if "--large" in sys.argv else "0.6B"
    for name, digest in [
        (
            "model_q4.onnx",
            weights[size],
        ),
        (
            "tokenizer.json",
            "e7a95fce95bf5b0946d0ddb3f9d7caa030b7e850bbe92b0edb26bcf563e9f3d5",
        ),
        (
            "tokenizer_config.json",
            "7c5194eecfd95a4dcbd6b4b502af785d2541fd65a388d1cae7ad43693c67b802",
        ),
    ]:
        check = sha256()
        with (folder / name).open("rb") as f:
            while block := f.read(1024 * 1024):
                check.update(block)
        if check.hexdigest() != digest:
            raise ValueError(name)
    opts = ort.SessionOptions()
    opts.intra_op_num_threads = 2
    opts.inter_op_num_threads = 1
    session = ort.InferenceSession(
        str(folder / "model_q4.onnx"), opts, providers=["CPUExecutionProvider"]
    )
    tokenizer = Tokenizer.from_file(str(folder / "tokenizer.json"))
    template = SandboxedEnvironment().from_string(
        json.loads((folder / "tokenizer_config.json").read_text())["chat_template"]
    )
    registry = Registry("components", {}, {}, None, None)
    if variant:
        from arvadio import Display

        registry.display = Display(mode="components", tool_schema=variant)
    from display_cases import cases, followup_cases

    dataset = list(cases()) if extended else [(k, p, []) for k, p in CASES] * 3
    if "--followup" in sys.argv:
        dataset = list(followup_cases())
    checkpoint = (
        Path(sys.argv[sys.argv.index("--resume") + 1])
        if "--resume" in sys.argv
        else None
    )
    previous = []
    if checkpoint and checkpoint.exists():
        previous = [json.loads(line) for line in checkpoint.read_text().splitlines()]
        if len(previous) > len(dataset):
            raise ValueError("Checkpoint is longer than the selected evaluation")
    for trial, (expected, prompt, history) in enumerate(dataset):
        allowed = (
            select(prompt, registry.allowed(), registry)
            if relevant(prompt, registry)
            else ()
        )
        messages = [*history, {"role": "user", "content": prompt}]
        if allowed:
            messages.insert(
                0, {"role": "system", "content": instructions(registry, allowed)}
            )
        prefix = template.render(
            messages=messages,
            tools=definitions(allowed, registry) if variant else definitions(allowed),
            add_generation_prompt=True,
            enable_thinking=False,
        )
        tokens = tokenizer.encode(prefix).ids
        record = {
            "trial": trial,
            "model": "Qwen3-" + size + "-Q4",
            "variant": variant,
            "input_sha256": sha256(prefix.encode()).hexdigest(),
            "history": history,
            "expected": expected,
            "prompt": prompt,
            "input_tokens": len(tokens),
            "offered": bool(allowed),
            "allowed": list(allowed),
        }
        if trial < len(previous):
            if not record.items() <= previous[trial].items():
                raise ValueError(f"Configuration or prompt mismatch at trial {trial}")
            continue
        past = {
            i.name: np.empty((1, 8, 0, 128), np.float32)
            for i in session.get_inputs()[3:]
        }
        output = []
        pos = 0
        start = time.monotonic()
        for _ in range(192):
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
            if token == tokenizer.token_to_id("<|im_end|>"):
                break
            output.append(token)
            past = dict(zip(past, cache, strict=True))
            tokens = [token]
            pos = end
        text = tokenizer.decode(output, skip_special_tokens=False)
        record.update(
            seconds=round(time.monotonic() - start, 3),
            raw=text,
            output_tokens=len(output),
            actual="text" if text.strip() else "empty",
        )
        if "<tool_call>" in text:
            try:
                calls = [
                    json.loads(v)
                    for v in re.findall(
                        r"<tool_call>(.*?)</tool_call>", text, re.DOTALL
                    )
                ]
                reply = AIMessage(
                    content="",
                    tool_calls=[
                        {"name": c["name"], "args": c["arguments"], "id": str(i)}
                        for i, c in enumerate(calls)
                    ],
                )
                item = surface(reply, registry, allowed, "local", 0)
                record["actual"] = item["spec"]["type"]
            except (ValueError, KeyError, TypeError, AttributeError) as exc:
                record.update(actual="invalid", exception=type(exc).__name__)
        line = json.dumps(record, ensure_ascii=False)
        if checkpoint:
            with checkpoint.open("a", encoding="utf-8") as out:
                print(line, file=out, flush=True)
        else:
            print(line, flush=True)


if __name__ == "__main__":
    main(
        Path(sys.argv[1]),
        sys.argv[2] if len(sys.argv) > 2 else None,
        "--extended" in sys.argv,
    )
