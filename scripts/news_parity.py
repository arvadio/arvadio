"""Run from repository root with test and inference benchmark dependencies."""

import json
import runpy
import sys
import tempfile
from pathlib import Path

from inference_benchmark import load_model

if __name__ == "__main__":
    compare = runpy.run_path("tests/test_server.py")["compare_news"]
    generate = load_model(Path(sys.argv[1]), max_tokens=128)
    for trial in range(int(sys.argv[2])):
        with tempfile.TemporaryDirectory() as directory:
            for i, (body, output) in enumerate(compare(Path(directory), generate)):
                print(
                    json.dumps(
                        {
                            "trial": trial,
                            "history": bool(i // 2),
                            "path": "served" if i % 2 else "native",
                            "request": body,
                            "output": output,
                        }
                    ),
                    flush=True,
                )
