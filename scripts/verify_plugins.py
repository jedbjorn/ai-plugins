"""Run a real, local sample using an installed package or its checkout. No credentials or user files."""

import argparse
from importlib.util import find_spec
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = ROOT / "docs/examples"
PRODUCTS = {"video": "video-pipeline", "slides": "presentation-pipeline", "gsd": "gsd",
            "a-lotta": "a-lotta", "wtf": "wtf", "state": "state"}
PORTABLE = ("gsd", "a-lotta", "wtf", "state")
FONTS = ("DMMono-Regular.ttf", "InstrumentSans-Variable.ttf", "InstrumentSerif-Regular.ttf", "InstrumentSerif-Italic.ttf")


def package(product, windows=None):
    if product in PORTABLE:
        return ROOT / "plugins" / product
    if windows is None:
        windows = sys.platform == "win32"
    return ROOT / "plugins" / ("windows" if windows else "arch-linux") / (
        PRODUCTS[product] + ("-windows" if windows else ""))


def run(cwd, *args, **env):
    cmd = [sys.executable, "-B", *args] if str(args[0]).endswith(".py") else args
    result = subprocess.run(cmd, cwd=cwd, env={**os.environ, "PYTHONUTF8": "1", **env},
                            capture_output=True, encoding="utf-8", errors="replace", timeout=180)
    if result.returncode:
        raise RuntimeError(f"{Path(args[0]).name} failed. " + (result.stdout + result.stderr)[-1500:])
    return result.stdout.strip()


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def thumbnails(tools, output):
    """Make two ordered, editable thumbnail pages entirely offline."""
    brand = output / "brand.json"
    shutil.copyfile(tools.parent / "templates/brand/brand.json", brand)
    folder = output / "thumbnail-templates"
    folder.mkdir()
    line = dict(slot="headline", text="Replace me", font="body", size=48, x=36, y=32,
                w=1050, color="#ffffff", italic=False, bold=True, k=0)
    layout = dict(title="Example", bg="#222222", layers=[line])
    (folder / "layouts.json").write_text(json.dumps({"demo": layout}), encoding="utf-8")
    pages = [dict(layout="demo", title=t, fields={"headline": t}) for t in ("Café & tram", "Before six")]
    concepts = output / "choices.json"
    concepts.write_text(json.dumps(pages, ensure_ascii=False), encoding="utf-8")
    run(output, tools / "thumbnail_set.py", brand, "proofs", "--episode", concepts, "--zip-only")
    with ZipFile(output / "proofs/canva.zip") as archive:
        require(archive.namelist() == ["index.html"], "Unexpected thumbnail assets.")
        page = archive.read("index.html").decode()
        require(page.count('data-document-role="page"') == 2 and "Replace me" not in page and
                0 <= page.find("Café &amp; tram") < page.find("Before six"), "Invalid thumbnail pages.")


def video(tools, output, full):
    source = EXAMPLES / "video"
    resolved = output / "resolved.json"
    page = output / "review.html"
    run(output, tools / "cutlist.py", "resolve", source / "transcript.json", source / "paper-edit.json", resolved)
    run(output, tools / "paper_edit_html.py", source / "transcript.json", resolved, source / "notes.json",
        page, "--overlays", source / "overlays.json")
    data = json.loads(resolved.read_bytes())
    require(len(data["keeps"]) == 4 and data["total_seconds"] == 17 and
            "before six" in page.read_text(encoding="utf-8"), "Unexpected paper edit.")
    checks = ["4 keeps", "17-second HTML edit"]
    thumbnails(tools, output)
    checks.append("2 editable thumbnail pages")
    if full:
        require(shutil.which("ffmpeg") and shutil.which("ffprobe"), "Video export needs FFmpeg and ffprobe.")
        run(output, "ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc2=s=320x180:r=30",
            "-f", "lavfi", "-i", "sine=frequency=440:sample_rate=48000", "-t", "25", "-c:v",
            "libx264", "-preset", "ultrafast", "-c:a", "aac", "source.mp4")
        run(output, tools / "cutlist.py", "render", resolved, "source.mp4", "cut.mp4")
        probe = json.loads(run(output, "ffprobe", "-v", "error", "-show_entries",
                               "stream=codec_name,width,height:format=duration", "-of", "json", "cut.mp4"))
        streams = {s["codec_name"]: s for s in probe["streams"]}
        require("aac" in streams and streams.get("h264", {}).get("width") == 1920
                and streams["h264"]["height"] == 1080 and abs(float(probe["format"]["duration"]) - 17) < .1,
                f"Bad cut. {probe}")
        run(output, "ffmpeg", "-v", "error", "-xerror", "-i", "cut.mp4", "-f", "null", "-")
        checks.append("1080p H.264 + AAC rendered and decoded")
    return checks


def slides(tools, output, full):
    deck = output / "deck"
    shutil.copytree(EXAMPLES / "deck", deck)
    run(output, tools / "deck.py", "fonts", deck, *FONTS)
    run(output, tools / "build.py", deck, "--brand", deck / "brand.json")
    require((deck / "dist/index.html").is_file(), "Missing offline HTML.")
    checks = ["4-slide HTML deck"]
    if full:
        require(find_spec("PIL"), "The complete slide check needs Pillow.")
        result = run(output, tools / "check.py", "all", deck / "dist")
        require("all checks passed" in result, result)
        run(output, tools / "deck.py", "package", deck)
        run(output, tools / "deck.py", "pdf", deck)
        with ZipFile(deck / "export/deck.zip") as archive:
            require(archive.testzip() is None and "deck/index.html" in archive.namelist(), "Invalid ZIP.")
        require((deck / "export/deck.pdf").read_bytes().startswith(b"%PDF-"), "Invalid PDF.")
        checks += ["3 browser sizes", "offline playback", "presenter controls", "ZIP", "PDF"]
    return checks


def gsd(tools, output, full):
    checks = ["standalone reminder", "no host settings or MCP configuration", "files on copies",
              "changed originals refused"]
    tests = ["Workspaces.test_only_a_static_reminder_runs_automatically", "Workspaces.test_no_git",
             "Workspaces.test_changed_original_and_review_copy"]
    if full:
        tests = []
        checks += ["four-correction limit", "path checks"]
        if shutil.which("git"):
            checks += ["separate Git worktrees"]
    run(output, ROOT / "tests/test_gsd_portable.py", *tests, TEST_GSD_PLUGIN=str(tools.parent))
    return checks


def pages(tools, output, full):
    result = run(output, tools / "page.py", "example")
    require(json.loads(result)["title"], "Missing example.")
    tests = [] if full else ["Both"]
    run(output, ROOT / "tests/test_pages.py", *tests, TEST_PAGES_PLUGIN=str(tools.parent))
    return ["example page served locally", "copy page without a server"] + (
        ["answers in parts", "browser checks where available"] if full else [])


def state(tools, output, full):
    tests = [] if full else ["List.test_the_example_becomes_a_page"]
    run(output, ROOT / "tests/test_state.py", *tests, TEST_STATE_PLUGIN=str(tools.parent))
    return ["example list served locally"] + (
        ["progress and estimate", "push hook", "browser checks where available"] if full else [])


def verify(product, plugin, full=False):
    versions = set()
    for host in ("claude", "codex"):
        manifest = json.loads((plugin / f".{host}-plugin/plugin.json").read_bytes())
        require(manifest["name"] == package(product).name, "Wrong package for this platform.")
        versions.add(manifest["version"])
    require(len(versions) == 1, "The installed host manifests disagree on version.")
    expected = package(product) / "skills"
    for source in expected.glob("*/SKILL.md"):
        skill = plugin / "skills" / source.parent.name / "SKILL.md"
        require(skill.read_text(encoding="utf-8") == source.read_text(encoding="utf-8"),
                f"The installed {source.parent.name} skill differs from the selected version.")
    with tempfile.TemporaryDirectory(prefix="plugin check ") as tmp:
        checks = {"video": video, "slides": slides, "gsd": gsd, "a-lotta": pages, "wtf": pages, "state": state}[product](plugin / "tools", Path(tmp), full)
    return dict(package=manifest["name"], version=manifest["version"], verified=checks)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("product", choices=[*PRODUCTS, "all"])
    parser.add_argument("--full", action="store_true")
    parser.add_argument("--installed", type=Path, help="Local installed root for one product")
    args = parser.parse_args()
    if args.installed and args.product == "all":
        parser.error("Use --installed with a single product.")
    for name in PRODUCTS if args.product == "all" else [args.product]:
        print(json.dumps(verify(name, (args.installed or package(name)).resolve(), args.full)), flush=True)
