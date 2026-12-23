"""Build the public site, guides and examples. Run from a checkout with Markdown and Chromium."""

from datetime import date
from html import escape
import json
from pathlib import Path
import re
import shutil
from string import Template
import subprocess
import sys
import tempfile
from urllib.parse import quote, urlsplit

import site_stats
from verify_plugins import PORTABLE

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
ORIGIN = "https://jedbjorn.github.io/ai-plugins/"
REPO = "https://github.com/jedbjorn/ai-plugins"
GUIDES = {
    "guides": ("README", "All guides", "Choose a plugin and see a working example before installing."),
    "install": ("install", "Installation", "Install a plugin through a local agent, check setup and manage privacy."),
    "video": ("video", "Video Pipeline", "Edit an English recording by transcript and review cuts, sound and screen redaction."),
    "presentations": ("presentations", "Presentation Pipeline", "Build, check and export a branded offline presentation with your local agent."),
    "gsd": ("gsd", "GSD", "Try an independently reviewed task in Claude Code, ChatGPT desktop or Codex."),
    "a-lotta": ("a-lotta", "A-Lotta", "Answer your agent's questions ten at a time while the chat continues."),
    "wtf": ("wtf", "WTF", "Consolidate your decisions, settle conflicts and clean up stale context."),
    "state": ("state", "State", "See where a large project stands, with progress and time left worked out for you."),
    "maintainers": ("maintainers", "Maintainers", "Test the plugins, package a release and publish this site."),
}
FONTS = ("DMMono-Regular.ttf", "InstrumentSans-Variable.ttf", "InstrumentSerif-Regular.ttf", "InstrumentSerif-Italic.ttf")


def read(path):
    return path.read_text(encoding="utf-8")


def write(path, text):
    path.write_text(text, encoding="utf-8")


def packages():
    """Publish one request per product. Both hosts must offer every applicable edition."""
    claude = json.loads(read(ROOT / ".claude-plugin/marketplace.json"))["plugins"]
    codex = json.loads(read(ROOT / ".agents/plugins/marketplace.json"))["plugins"]
    sources = {p["name"]: ROOT / p["source"] for p in claude}
    if sources != {p["name"]: ROOT / p["source"]["path"] for p in codex}:
        raise ValueError("Both catalogs must point at the same plugin folders.")
    readme = read(ROOT / "README.md")
    seen = set()
    for title, directory, columns in re.findall(r"^\| \[([^\]]+)\]\((plugins/[^)]+)\) \| (.*)\|$", readme, re.M):
        folder = ROOT / directory
        name = folder.name
        icon = {"video-pipeline": "video", "presentation-pipeline": "slides", "gsd": "gsd",
                "a-lotta": "a-lotta", "wtf": "wtf", "state": "state"}[name]
        editions = [name] if name in PORTABLE else [name, name + "-windows"]
        prompt, = re.findall(r"```text\n(.*?)\n```", read(folder / "README.md"), re.S)
        if readme.count(prompt) != 1 or REPO not in prompt or len(prompt) > 160:
            raise ValueError(f"Check the shared install request for {name}.")
        versions = []
        for edition in editions:
            source = sources[edition]
            if edition in seen or source.name != edition or prompt not in read(source / "README.md"):
                raise ValueError(f"Unexpected edition or install prompt for {edition}.")
            seen.add(edition)
            manifests = [json.loads(read(source / f".{host}-plugin/plugin.json")) for host in ("claude", "codex")]
            if {m["name"] for m in manifests} != {edition} or len({m["version"] for m in manifests}) != 1:
                raise ValueError(f"Check the manifests for {edition}.")
            versions.append(manifests[0]["version"])
        # Separate desktop and CLI support on Windows. The installer chooses the edition.
        support = ["yes", "yes", "yes", "yes", "yes", "partial"]
        expected = " | ".join({"yes": "✅", "no": "❌", "partial": "🟡 Partial"}[v] for v in support)
        if columns.split() != expected.split():
            raise ValueError(f"Check support in README.md for {name}")
        label = "v" + versions[0]
        if len(set(versions)) > 1:
            label += " · Win v" + versions[1]
        yield name, title, icon, label, support, prompt
    if seen != set(sources):
        raise ValueError("The support table and marketplace entries differ")


def installation_table():
    rows = []
    for name, title, icon, version, support, prompt in packages():
        columns = []
        for value in support:
            mark, meaning = {"yes": ("✓", "Supported"), "no": ("✕", "Unsupported"),
                             "partial": ("◐", "Partial support")}[value]
            columns.append(f'<td><span class="{value}" aria-hidden="true">{mark}</span>'
                           f'<span class="sr">{meaning}</span></td>')
        label = escape(title)
        alias = f'<span id="install-{name}-windows" class="legacy-anchor"></span>' if name not in PORTABLE else ""
        draft = "codex://threads/new?prompt=" + quote(prompt, safe="")
        rows.append(f"""<tbody id="install-{name}" data-edition="{label}">
          <tr>
            <th scope="row">{alias}<div class="edition"><img src="assets/{icon}.svg" alt="" width="40" height="40">
              <div>{label}<small>{escape(version)}</small></div>
            </div></th>
            {"".join(columns)}
            <td class="copy-cell"><button type="button" class="copy" data-copy="text-{name}" aria-label="Copy for agent · {label} install prompt" hidden>Copy for agent</button>
              <a class="preview" href="#text-{name}" aria-label="View {label} install prompt">View prompt</a>
            </td>
          </tr>
          <tr class="prompt-row"><td colspan="8"><div class="install-draft">
            <p id="text-{name}" class="prompt" tabindex="0">{escape(prompt)}</p>
            <a class="link" href="{draft}">Open draft in ChatGPT desktop<span class="sr"> for {label}</span> <span aria-hidden="true">↗</span></a>
          </div></td></tr>
        </tbody>""")
    return "\n".join(rows)


def run(tool, *args):
    subprocess.run([sys.executable, "-B", tool, *args], check=True)


def examples(out):
    """Produce demos with the shipped tools. No user media, profiles or personal fonts."""
    source = DOCS / "examples"
    if sys.platform == "win32":
        video = ROOT / "plugins/windows/video-pipeline-windows/tools"
        deck = ROOT / "plugins/windows/presentation-pipeline-windows/tools"
    else:
        video = ROOT / "plugins/arch-linux/video-pipeline/tools"
        deck = ROOT / "plugins/arch-linux/presentation-pipeline/tools"
    out.mkdir()
    with tempfile.TemporaryDirectory() as tmp:
        talk = Path(tmp) / "deck"
        shutil.copytree(source / "deck", talk)
        run(deck / "deck.py", "fonts", talk, *FONTS)
        run(deck / "build.py", talk, "--brand", talk / "brand.json")
        run(deck / "deck.py", "package", talk)
        run(deck / "deck.py", "pdf", talk)
        shutil.copytree(talk / "dist", out / "deck", ignore=shutil.ignore_patterns(".*"))
        for file in ("deck.zip", "deck.pdf"):
            shutil.copyfile(talk / "export" / file, out / file)
        shutil.copytree(talk / "fonts", out.parent / "assets/fonts")

        script = source / "video"
        transcript = script / "transcript.json"
        resolved = Path(tmp) / "resolved.json"
        run(video / "cutlist.py", "resolve", transcript, script / "paper-edit.json", resolved)
        run(video / "paper_edit_html.py", transcript, resolved, script / "notes.json",
            out / "paper-edit.html", "--overlays", script / "overlays.json")
        return transcript_preview(json.loads(read(transcript)), json.loads(read(resolved)))


def transcript_preview(transcript, edit):
    """The demo edits whole sentences. Mark the two gaps on the timeline and in the transcript."""
    if (transcript["duration"], edit["total_seconds"]) != (25, 17):
        raise ValueError("Update the demo duration labels to match the transcript and cut")
    lines, wave = [], []
    keeps = {(k["start"], k["end"]) for k in edit["keeps"]}
    for sentence in transcript["segments"]:
        start, end = sentence["start"], sentence["end"]
        keep = (start, end) in keeps
        state = "kept" if keep else "removed"
        lines.append(f'<p class="{state}"><time datetime="PT{start}S">0:{start:02}</time><span>{escape(sentence["text"])}</span>'
                     f'<small>{"Keep" if keep else "Cut"}</small></p>')
        # A decorative meter, without making requests for audio.
        bars = "".join(f'<i style="height:{15 + (i*37 + i*i*7) % 79}%"></i>' for i in range(start*4, end*4))
        wave.append(f'<div class="{state}" style="flex:{end-start}">{bars}</div>')
    return "".join(lines), "".join(wave)


def site_link(match):
    """Keep Markdown links useful in both GitHub and the deployed project subdirectory."""
    href = match[1]
    if href.startswith(ORIGIN):
        return f'href="./{href[len(ORIGIN):]}"'
    parsed = urlsplit(href)
    if parsed.scheme or not parsed.path:
        return match[0]
    target = (DOCS / parsed.path).resolve()
    if not target.exists():
        raise ValueError(f"Broken guide link {href}")
    fragment = "#" + parsed.fragment if parsed.fragment else ""
    if target == ROOT / "README.md":
        anchor = {"#find-your-plugin": "#compatibility", "#install-with-your-agent": "#install"}[fragment]
        return f'href="./{anchor}"'
    for slug, (file, _, _) in GUIDES.items():
        if target == DOCS / (file + ".md"):
            return f'href="{slug}.html{fragment}"'
    kind = "tree" if target.is_dir() else "blob"
    return f'href="{REPO}/{kind}/main/{target.relative_to(ROOT).as_posix()}{fragment}"'


def guide(slug):
    import markdown
    name = GUIDES[slug][0]
    path = DOCS / f"{name}.md"
    article = markdown.markdown(read(path), extensions=["tables", "fenced_code", "toc"])
    article = re.sub(r'href="([^"]+)"', site_link, article)
    article = article.replace('<table>', '<div class="scroll"><table>').replace('</table>', '</table></div>')
    nav = "".join(f'<a href="{key}.html"' + (' aria-current="page"' if key == slug else '') +
                  f'>{label}</a>' for key, (_, label, _) in GUIDES.items())
    return f"""<div class="wrap guide">
      <nav class="guides" aria-label="Guides"><p class="eyebrow">Documentation</p>{nav}</nav>
      <article class="prose">{article}
        <p class="source"><a href="{REPO}/blob/main/docs/{name}.md">Read on GitHub ↗</a></p>
      </article>
    </div>"""


def build(out):
    shutil.copytree(DOCS / "assets", out / "assets")
    lines, wave = examples(out / "examples")
    counts = site_stats.render(out)
    clones, downloads = counts["clones"], counts["downloads"]
    home = Template(read(DOCS / "site/home.html")).substitute(
        lines=lines, wave=wave, matrix=installation_table(),
        clones=f"{clones['count']:,}", downloads=f"{downloads['count']:,}",
        clone_date=date.fromisoformat(clones["sampled"]).strftime("%d %b %Y"),
        download_date=date.fromisoformat(downloads["sampled"]).strftime("%d %b %Y"))
    page = Template(read(DOCS / "site/page.html"))
    title = "ai-plugins · Open-source plugins for Claude Code, ChatGPT and Codex"
    summary = ("Edit video by transcript, make offline presentations and get a second agent to check edits. Answer questions "
               "in batches, settle conflicting decisions and follow a long job. Try the examples.")
    write(out / "index.html", page.substitute(title=title, description=summary, canonical=ORIGIN, kind="home", body=home))
    for slug, (_, label, description) in GUIDES.items():
        write(out / f"{slug}.html", page.substitute(
            title=label + " · ai-plugins", description=escape(description), canonical=ORIGIN + slug + ".html",
            kind="docs", body=guide(slug)))
    urls = [ORIGIN, *(ORIGIN + key + ".html" for key in GUIDES)]
    write(out / "sitemap.xml", '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' +
          "".join(f"<url><loc>{url}</loc></url>\n" for url in urls) + "</urlset>\n")


if __name__ == "__main__":
    target = ROOT / "dist/site"
    target.parent.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=target.parent) as tmp:
        stage = Path(tmp) / "site"
        build(stage)
        if target.exists():
            if not (target / "sitemap.xml").is_file() or target.is_symlink():
                raise SystemExit(f"Refusing to overwrite an unrelated directory at {target}")
            target.rename(Path(tmp) / "previous")
        stage.rename(target)
    print(f"Built {target}")
