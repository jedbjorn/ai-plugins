"""Check the exact artifact that will be deployed to the GitHub Pages project path."""

from html.parser import HTMLParser
from pathlib import Path
import re
from urllib.parse import quote, unquote, urljoin, urlsplit
from xml.etree import ElementTree
from zipfile import ZipFile

from build_site import GUIDES, ORIGIN, ROOT, packages, read

SITE = ROOT / "dist/site"


class Page(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.path = path
        self.links = []
        self.ids = set()
        self.copies = []
        self.feed(read(path))
        self.close()

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if "id" in attrs:
            if attrs["id"] in self.ids:
                raise ValueError(f"{self.path} contains a duplicate id {attrs['id']}")
            self.ids.add(attrs["id"])
        for attr in ("href", "src", "poster"):
            if attr in attrs:
                self.links.append(attrs[attr])
        if attrs.get("property") == "og:image":
            self.links.append(attrs["content"])
        if "data-copy" in attrs:
            self.copies.append(attrs["data-copy"])


def check_link(pages, source, href):
    url = urljoin(ORIGIN + source.relative_to(SITE).as_posix(), href)
    target = urlsplit(url)
    if target.scheme == "codex" and href in {
            "codex://threads/new?prompt=" + quote(p[-1], safe="") for p in packages()}:
        return
    if target.scheme == "data":
        return
    if target.scheme != "https":
        raise ValueError(f"Unexpected URL in {source}: {href}")
    if target.netloc != urlsplit(ORIGIN).netloc:
        return
    if not url.startswith(ORIGIN):
        raise ValueError(f"Link leaves the project path in {source}: {href}")
    path = (SITE / unquote(target.path.removeprefix(urlsplit(ORIGIN).path))).resolve()
    if path.is_dir():
        path /= "index.html"
    if not path.is_relative_to(SITE) or not path.is_file():
        raise ValueError(f"Missing file from {source}: {href}")
    if path in pages and target.fragment and unquote(target.fragment) not in pages[path].ids:
        raise ValueError(f"Missing anchor from {source}: {href}")


def main():
    pages = {file: Page(file) for file in SITE.rglob("*.html")}
    home = SITE / "index.html"
    for src, page in pages.items():
        for link in page.links:
            check_link(pages, src, link)
    for css in SITE.rglob("*.css"):
        for link in re.findall(r"""url\(["']?([^)"']+)""", read(css)):
            check_link(pages, css, link)
    for file in (*SITE.rglob("*.svg"), SITE / "sitemap.xml"):
        ElementTree.parse(file)
    for link in re.findall(r'https://jedbjorn\.github\.io/ai-plugins/[^)"\s]*', read(ROOT / "README.md")):
        check_link(pages, home, link)
    for slug in GUIDES:
        check_link(pages, home, slug + ".html")
    expected = ["text-" + name for name, *_ in packages()]
    if pages[home].copies != expected or not set(expected).issubset(pages[home].ids):
        raise ValueError("Missing or misdirected install prompt")
    drafts = ["codex://threads/new?prompt=" + quote(p[-1], safe="") for p in packages()]
    if [link for link in pages[home].links if link.startswith("codex:")] != drafts:
        raise ValueError("Each plugin needs a matching unsent ChatGPT draft")
    if not (SITE / "examples/deck.pdf").read_bytes().startswith(b"%PDF-"):
        raise ValueError("Invalid sample PDF")
    with ZipFile(SITE / "examples/deck.zip") as deck:
        if deck.testzip() or "deck/index.html" not in deck.namelist():
            raise ValueError("Invalid offline deck")
    print(f"Checked {len(pages)} pages, {sum(len(p.links) for p in pages.values())} links and assets, "
          f"{len(expected)} prompts, all SVGs and the deck exports.")


if __name__ == "__main__":
    main()
