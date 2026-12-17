"""Build the host React sample against the read-only inventory graph and test it."""

import shutil
import socket
import subprocess
import tempfile
import time
from pathlib import Path
from threading import Thread

import uvicorn
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from playwright.sync_api import sync_playwright

import arvadio
from examples.inventory import build, options

root = Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory() as directory, socket.socket() as sock:
    project = Path(directory)
    (project / "node_modules").symlink_to(
        root / "web/node_modules", target_is_directory=True
    )
    for file in (root / "integrations/react").glob("*.ts*"):
        shutil.copy(file, project)
    (project / "index.html").write_text(
        '<!doctype html><div id="root"></div><script type="module" src="/main.tsx"></script>'
    )
    (project / "main.tsx").write_text(
        'import { createRoot } from "react-dom/client";import {Inventory} from "./Inventory";createRoot(document.getElementById("root")!).render(<Inventory/>);'
    )
    (project / "tsconfig.json").write_text(
        '{"compilerOptions":{"strict":true,"noEmit":true,"target":"ES2022","module":"ESNext","moduleResolution":"bundler","jsx":"react-jsx","skipLibCheck":true}}'
    )
    for command in (["tsc"], ["vite", "build"]):
        subprocess.run(
            [project / "node_modules/.bin" / command[0], *command[1:]],
            cwd=project,
            check=True,
        )
    app = FastAPI()
    app.mount("/assistant", arvadio.create_app(build(), **options()))
    app.mount("/", StaticFiles(directory=project / "dist", html=True))
    sock.bind(("127.0.0.1", 0))
    server = uvicorn.Server(uvicorn.Config(app, log_level="error"))
    worker = Thread(target=server.run, kwargs={"sockets": [sock]}, daemon=True)
    worker.start()
    try:
        for _ in range(100):
            if server.started:
                break
            time.sleep(0.05)
        assert server.started
        with sync_playwright() as pw:
            browser = pw.chromium.launch(executable_path=shutil.which("chromium"))
            page = browser.new_page()
            page.set_default_timeout(8000)
            page.goto(f"http://127.0.0.1:{sock.getsockname()[1]}/")
            for sku, text in [
                ("A104", "Available · 31 units"),
                ("B225", "Available · 0 units"),
                ("Z999", "No matching stock record"),
            ]:
                page.get_by_role("button", name=sku).click()
                page.get_by_text(text, exact=False).wait_for()
            assert page.locator("strong").count() == 2
            page.get_by_text("Clear view").click()
            assert page.locator("strong").count() == 0
            browser.close()
    finally:
        server.should_exit = True
        worker.join(5)
