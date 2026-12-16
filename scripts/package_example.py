"""Rebuild the reference archive without local data or credentials."""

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
        z.writestr(ZipInfo(name), Path(name).read_bytes(), compress_type=ZIP_DEFLATED)
