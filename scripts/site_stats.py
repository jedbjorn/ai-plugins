"""Read GitHub totals for the two public badges. Keep only the counts and sample dates."""

from datetime import datetime, timezone
from html import escape
import json
import os
from pathlib import Path
import subprocess
import sys

SNAPSHOT = Path(__file__).resolve().parents[1] / "docs/site/counts.json"
REPOSITORY = "jedbjorn/ai-plugins"


def github(path, *, paginate=False, traffic=False):
    args = ["gh", "api", f"repos/{REPOSITORY}/{path}"]
    if paginate:
        args.extend(("--paginate", "--slurp"))
    env = os.environ.copy()
    token = env.pop("TRAFFIC_TOKEN", None)
    if traffic and token:
        env["GH_TOKEN"] = token
    result = subprocess.run(args, check=True, capture_output=True, env=env)
    return json.loads(result.stdout)


def downloads(pages):
    """Count attached ZIPs only. GitHub lists checksums as separate assets."""
    return sum(asset["download_count"] for page in pages for release in page
               if not release["draft"] for asset in release["assets"]
               if asset["name"].lower().endswith(".zip") and asset["state"] == "uploaded")


def refresh(previous):
    today = datetime.now(timezone.utc).date().isoformat()
    result = dict(previous)
    for key in ("clones", "downloads"):
        try:
            if key == "clones":
                count = github("traffic/clones", traffic=True)["count"]
            else:
                count = downloads(github("releases?per_page=100", paginate=True))
            if type(count) is not int or count < 0:
                raise ValueError("Invalid count")
            result[key] = {"count": count, "sampled": today}
        except (OSError, subprocess.CalledProcessError, KeyError, ValueError, TypeError):
            if key not in previous:
                raise
            print(f"Using the dated {key} snapshot. Fresh GitHub data was unavailable.", file=sys.stderr)
    return result


def badge(label, value, color):
    """Small self-contained badges suitable for GitHub's image proxy."""
    a, b = 14 + 7 * len(label), 16 + 7 * len(value)
    title = escape(f"{label} {value}")
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{a+b}" height="20" role="img" aria-label="{title}">
<title>{title}</title>
<clipPath id="clip"><rect width="{a+b}" height="20" rx="3"/></clipPath>
<g clip-path="url(#clip)">
  <rect width="{a}" height="20" fill="#40413e"/>
  <rect x="{a}" width="{b}" height="20" fill="{color}"/>
</g>
<g fill="white" text-anchor="middle" font-family="DejaVu Sans Mono,monospace" font-size="11">
  <text x="{a/2}" y="14">{escape(label)}</text>
  <text x="{a+b/2}" y="14">{escape(value)}</text>
</g>
</svg>"""


def render(output):
    counts = json.loads(SNAPSHOT.read_text())
    folder = output / "badges"
    folder.mkdir()
    for key, label, color in (("clones", "clones / 14d", "#24734c"),
                              ("downloads", "ZIP downloads", "#394dc9")):
        row = counts[key]
        value = f"{row['count']:,}"
        date = datetime.strptime(row["sampled"], "%Y-%m-%d").strftime("%d %b %Y")
        svg = badge(f"{label} · {date}", value, color)
        (folder / f"{key}.svg").write_text(svg, encoding="utf-8")
    return counts


if __name__ == "__main__":
    old = json.loads(SNAPSHOT.read_text()) if SNAPSHOT.exists() else {}
    new = refresh(old)
    SNAPSHOT.write_text(json.dumps(new, indent=2) + "\n")
    print(new)
