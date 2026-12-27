"""Write a standalone GSD drift report and request a local browser once."""
import argparse
from html import escape
import json
import os
from pathlib import Path
import shutil
from string import Template
import subprocess
import sys
import tempfile


def browse(page):
    """Use the same desktop launchers as the other plugins' local pages."""
    url = page.as_uri()
    try:
        if sys.platform == "win32":
            os.startfile(url)
            return True
        names = ["open"] if sys.platform == "darwin" else ["wslview", "xdg-open"]
        launcher = next(filter(None, map(shutil.which, names)), None)
        screen = sys.platform == "darwin" or os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY")
        if not launcher or not (screen or launcher.endswith("wslview")):
            return False
        subprocess.Popen([launcher, url], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                         stderr=subprocess.DEVNULL, start_new_session=True)
        return True
    except OSError:
        return False


def field(record, key):
    value = record.get(key) if isinstance(record, dict) else None
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"Expected text for {key}")
    return escape(value.strip())


def render(data, events):
    rows = []
    opened = 0
    for event in events:
        heading = field(event, "title")
        status = field(event, "status")
        if status not in ("resolved", "open"):
            raise ValueError("Expected resolved or open for status")
        opened += status == "open"
        rows.append(f'<section><div class="heading"><h2>{heading}</h2>'
                    f'<span class="{status}">{status.title()}</span></div>'
                    f'<dl><dt>What happened</dt><dd>{field(event, "encountered")}</dd>'
                    f'<dt>How we responded</dt><dd>{field(event, "action")}</dd>'
                    f'<dt>Result</dt><dd>{field(event, "outcome")}</dd></dl></section>')
    template = Path(__file__).resolve().parents[1] / "templates/drift.html"
    return Template(template.read_text(encoding="utf-8")).substitute(
        title=field(data, "title"), scope=field(data, "scope"), resolved=len(rows) - opened,
        opened=opened, rows="\n".join(rows))


def report(data, browser):
    events = data.get("drift") if isinstance(data, dict) else None
    if not isinstance(events, list):
        raise ValueError("Expected a drift list")
    if not events:
        return dict(page=None, browser="not opened")
    html = render(data, events)
    page = Path(tempfile.mkdtemp(prefix="gsd-report-")).resolve() / "drift.html"
    page.write_text(html, encoding="utf-8")
    started = browser and browse(page)
    return dict(page=str(page), browser="started, not confirmed" if started else "not opened")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("request", type=Path, nargs="?", help="JSON file, or read JSON from standard input")
    parser.add_argument("--no-browser", action="store_true")
    args = parser.parse_args()
    try:
        raw = args.request.read_bytes() if args.request else sys.stdin.buffer.read()
        print(json.dumps(report(json.loads(raw), not args.no_browser)))
    except (OSError, ValueError) as error:
        sys.exit(f"GSD report unavailable. {error}")
