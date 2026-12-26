"""Verify internal routes and canonical URLs in the built Starlight site."""

import json
import xml.etree.ElementTree as ET
from html import unescape
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urljoin, urlparse

ROOT = Path("website/dist")
SITE = "https://arvadio.github.io/"
errors = []
titles = set()
anchors = {}
references = []


class Links(HTMLParser):
    def __init__(self, file):
        super().__init__()
        self.route = "/" + str(file.relative_to(ROOT)).removesuffix("index.html")
        self.canonical = None
        self.meta = {}
        self.markdown = None
        self.icon = None
        self.schema = None
        self.read_schema = False
        self.title = ""
        self.h1 = 0
        self.in_title = False
        anchors[file] = set()
        self.file = file
        self.feed(file.read_text())
        if file.name == "index.html":
            pages.add(self.canonical)
            if not self.title.strip() or self.title in titles or self.h1 != 1:
                errors.append(f"Invalid title or H1 count for {self.route}")
            titles.add(self.title)
            if self.route == "/":
                identity = "Arvadio — AI Agent Development Toolkit"
                if any(
                    x != identity
                    for x in [
                        self.title,
                        self.meta.get("og:title"),
                        self.meta.get("twitter:title"),
                    ]
                ):
                    errors.append("Homepage title differs from toolkit identity")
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
        if self.in_title:
            self.title += data
        if self.read_schema:
            self.schema = json.loads(data)

    def handle_endtag(self, tag):
        if tag == "title":
            self.in_title = False
        if tag == "script":
            self.read_schema = False

    def handle_starttag(self, tag, attrs):
        fields = dict(attrs)
        if tag == "title":
            self.in_title = True
        if tag == "h1":
            self.h1 += 1
        if "id" in fields:
            anchors[self.file].add(fields["id"])
        if tag == "link" and fields.get("rel") == "icon":
            self.icon = fields.get("href"), fields.get("sizes")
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
        if not link:
            return
        url = urlparse(urljoin(SITE + self.route.lstrip("/"), link))
        if url.hostname != "arvadio.github.io":
            return
        target = ROOT / unquote(url.path).lstrip("/")
        if url.fragment and tag == "a":
            page = target / "index.html" if target.is_dir() else target
            if page.suffix == ".html":
                references.append((self.route, page, unquote(url.fragment)))
        if not target.is_file() and not (target / "index.html").is_file():
            errors.append(f"{self.route} links to missing {link}")


files = list(ROOT.rglob("*.html"))
if not files:
    raise SystemExit("Build the site first")
guide_index = (ROOT / "llms.txt").read_text()
full = (ROOT / "llms-full.txt").read_text()
pages, descriptions = set(), set()
for file in files:
    doc = Links(file)
    if file == ROOT / "index.html":
        graph = {node["@type"]: node for node in (doc.schema or {}).get("@graph", [])}
        site = graph.get("WebSite", {})
        app = graph.get("SoftwareApplication", {})
        package = "https://pypi.org/project/arvadio/"
        if (
            site.get("name") != "Arvadio"
            or site.get("url") != SITE
            or doc.meta.get("og:site_name") != "Arvadio"
        ):
            errors.append("Check Arvadio site identity")
        if (
            doc.icon != ("/favicon.png", "96x96")
            or not (ROOT / "favicon.ico").is_file()
        ):
            errors.append("Missing favicon or incorrect dimensions")
        if app.get("downloadUrl") != package or package not in guide_index:
            errors.append("Missing link to the Arvadio package")
        version = app.get("softwareVersion")
        for filename in ["signatures.md", "openapi.json"]:
            path = f"releases/{version}/{filename}"
            if SITE + path not in guide_index or not (ROOT / path).is_file():
                errors.append(f"Missing published contract {path}")
offline = (ROOT / "arvadio-assistant.md").read_text()
for guide in [
    "overview",
    "quickstart/existing",
    "quickstart/langgraph",
    "streaming",
    "threads",
    "generative-ui/langgraph",
    "debugging",
]:
    article = (ROOT / "markdown" / (guide + ".md")).read_text()
    if article not in offline:
        errors.append(f"Offline guide missing {guide}")
    paragraphs = article.split("\n\n")
    if len(paragraphs) > 3 and paragraphs[2] == paragraphs[3]:
        errors.append(f"Repeated guide introduction in {guide}")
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
for source, target, fragment in references:
    if fragment not in anchors.get(target, set()):
        errors.append(f"{source} links to missing {target}#{fragment}")
error_text = unescape((ROOT / "errors/index.html").read_text())
for key, route in json.loads(Path("website/src/catalog.json").read_text()).items():
    base, _, fragment = route.partition("#")
    target = ROOT / base / "index.html"
    if target not in anchors or (fragment and fragment not in anchors[target]):
        errors.append(f"Search destination missing: {route}")
    if len(key) > 32 and route.startswith("errors/") and key not in error_text:
        errors.append(f"Diagnostic text missing from public reference: {key}")
if listed != pages:
    errors.append(f"Sitemap and canonical URLs differ: {listed ^ pages}")
if errors:
    raise SystemExit("\n".join(errors))
print(f"Verified local routes, assets and canonical URLs on {len(files)} HTML pages")
