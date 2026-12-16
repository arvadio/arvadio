"""Rebuild the downloadable examples without local data or credentials."""

from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

files = [
    "examples/company/service.py",
    "examples/company/client.py",
    "examples/company/.env.example",
    "examples/company/README.md",
    "deploy/nginx.conf",
    "deploy/runtime.txt",
    "tests/test_company.py",
    "tests/test_operations.py",
    "Dockerfile",
    "compose.yaml",
    ".env.example",
    ".dockerignore",
    "LICENSE",
    "NOTICE",
    "THIRD_PARTY_NOTICES.md",
]
with ZipFile("website/public/support-desk.zip", "w") as z:
    for name in sorted(files):
        source = Path("examples/company/Dockerfile" if name == "Dockerfile" else name)
        z.writestr(ZipInfo(name), source.read_bytes(), compress_type=ZIP_DEFLATED)
    z.writestr(
        ZipInfo("README.md"),
        Path("examples/company/README.md").read_bytes(),
        compress_type=ZIP_DEFLATED,
    )

for folder, archive in (("dispatch", "dispatch"), ("pdf_reader", "pdf-reader")):
    with ZipFile(f"website/public/{archive}.zip", "w") as z:
        for name in ("README.md", "app.py", "main.py"):
            source = Path("examples") / folder / name
            z.writestr(ZipInfo(name), source.read_bytes(), compress_type=ZIP_DEFLATED)
