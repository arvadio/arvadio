"""Verify internal routes and canonical URLs in the built Starlight site."""

from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urljoin, urlparse

ROOT = Path("website/dist")
SITE = "https://arvadio.github.io/"
errors = []


class Links(HTMLParser):
    def __init__(self, file):
        super().__init__()
        self.route = "/" + str(file.relative_to(ROOT)).removesuffix("index.html")
        self.canonical = None
        self.feed(file.read_text())
        if file.name == "index.html" and self.canonical != SITE + self.route.lstrip(
            "/"
        ):
            errors.append(f"{self.route} has canonical {self.canonical}")

    def handle_starttag(self, tag, attrs):
        fields = dict(attrs)
        if tag == "link" and fields.get("rel") == "canonical":
            self.canonical = fields["href"]
            return
        link = fields.get("href") or fields.get("src")
        if not link or link.startswith("#"):
            return
        url = urlparse(urljoin(SITE + self.route.lstrip("/"), link))
        if url.hostname != "arvadio.github.io":
            return
        target = ROOT / unquote(url.path).lstrip("/")
        if not target.is_file() and not (target / "index.html").is_file():
            errors.append(f"{self.route} links to missing {link}")


files = list(ROOT.rglob("*.html"))
if not files:
    raise SystemExit("Build the site first")
for file in files:
    Links(file)
if errors:
    raise SystemExit("\n".join(errors))
print(f"Verified local routes, assets and canonical URLs on {len(files)} HTML pages")
