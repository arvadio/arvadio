"""Verify internal routes and canonical URLs in the built Starlight site."""

import json
import xml.etree.ElementTree as ET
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
        self.meta = {}
        self.markdown = None
        self.schema = None
        self.read_schema = False
        self.feed(file.read_text())
        if file.name == "index.html":
            pages.add(self.canonical)
            description = self.meta.get("description")
            if not description or description in descriptions:
                errors.append(f"Missing or reused description for {self.route}")
            descriptions.add(description)
            if "noindex" in self.meta.get("robots", "") or not self.meta.get(
                "og:image"
            ):
                errors.append(f"Check indexing and preview settings on {self.route}")
            if not self.schema or not any(
                node.get("url") == self.canonical for node in self.schema["@graph"]
            ):
                errors.append(f"Missing structured page data for {self.route}")
            if not self.markdown or self.markdown not in guide_index:
                errors.append(f"Missing AI index entry for {self.route}")
            elif (
                ROOT / urlparse(self.markdown).path.lstrip("/")
            ).read_text() not in full:
                errors.append(f"Missing Markdown in full export for {self.route}")
        if file.name == "index.html" and self.canonical != SITE + self.route.lstrip(
            "/"
        ):
            errors.append(f"{self.route} has canonical {self.canonical}")

    def handle_data(self, data):
        if self.read_schema:
            self.schema = json.loads(data)

    def handle_endtag(self, tag):
        if tag == "script":
            self.read_schema = False

    def handle_starttag(self, tag, attrs):
        fields = dict(attrs)
        if tag == "meta":
            self.meta[fields.get("name") or fields.get("property")] = fields.get(
                "content", ""
            )
        if tag == "script" and fields.get("type") == "application/ld+json":
            self.read_schema = True
        if tag == "link" and fields.get("type") == "text/markdown":
            self.markdown = fields["href"]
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
guide_index = (ROOT / "llms.txt").read_text()
full = (ROOT / "llms-full.txt").read_text()
pages, descriptions = set(), set()
for file in files:
    Links(file)
robots = (ROOT / "robots.txt").read_text()
if (
    f"Sitemap: {SITE}sitemap-index.xml" not in robots
    or "User-agent: *" not in robots
    or "Allow: /" not in robots
):
    errors.append("Check crawler access and sitemap in robots.txt")
listed = set()
for loc in ET.parse(ROOT / "sitemap-index.xml").iterfind(".//{*}loc"):
    sitemap = ROOT / loc.text.removeprefix(SITE)
    listed.update(url.text for url in ET.parse(sitemap).iterfind(".//{*}loc"))
if listed != pages:
    errors.append(f"Sitemap and canonical URLs differ: {listed ^ pages}")
if errors:
    raise SystemExit("\n".join(errors))
print(f"Verified local routes, assets and canonical URLs on {len(files)} HTML pages")
