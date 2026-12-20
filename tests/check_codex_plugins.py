"""Verify that ChatGPT's or Codex's app server discovers the installed skills. No model calls."""

import argparse
import asyncio
import os
from pathlib import Path
import sys
import tempfile

from check_codex_layers import ROOT, query
sys.path.insert(0, str(ROOT / "scripts"))
from install import executable
from verify_plugins import PRODUCTS, package, require
sys.path.pop(0)


def check(host, profile):
    profile = profile.resolve(strict=True)
    cache = profile / "plugins/cache/video-tools"
    require(cache.is_dir(), "Provide the test profile where all three products were installed.")
    env = dict(os.environ, CODEX_HOME=str(profile))
    with tempfile.TemporaryDirectory() as work:
        request = query(executable(host), work, env, "skills/list", {"cwds": [work], "forceReload": True})
        data, = asyncio.run(asyncio.wait_for(request, timeout=30))["data"]
    require(not data["errors"], f"Skill discovery errors: {data['errors']}")
    for product in PRODUCTS:
        source = package(product)
        expected = {f"{source.name}:{p.parent.name}" for p in (source / "skills").glob("*/SKILL.md")}
        active = [s for s in data["skills"] if s["enabled"] and
                  s.get("pluginId") == source.name + "@video-tools"]
        names = {s["name"] for s in active}
        require(expected and len(active) == len(expected) and names == expected,
                f"{source.name} expected {sorted(expected)}, found {sorted(names)}")
        for skill in active:
            path = Path(skill["path"]).resolve(strict=True)
            require(path.is_relative_to(cache / source.name), f"Wrong plugin location for {skill['name']}.")
            current = source / "skills" / path.parent.name / "SKILL.md"
            require(path.read_text(encoding="utf-8") == current.read_text(encoding="utf-8"),
                    f"Unexpected content for {skill['name']}.")
        print(f"{host} discovered all {len(active)} {source.name} skills.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host", choices=("chatgpt", "codex"), required=True)
    parser.add_argument("profile", type=Path)
    args = parser.parse_args()
    check(args.host, args.profile)
