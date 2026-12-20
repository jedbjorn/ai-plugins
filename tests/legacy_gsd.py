"""Assemble the historical Linux hook adapter in a disposable test directory only."""

import json
from pathlib import Path
import shutil
import sys

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "tests/fixtures/gsd-legacy"


def prepare(destination):
    if sys.platform != "linux":
        raise RuntimeError("The legacy regression tests run on Linux.")
    source = ROOT / "plugins/gsd"
    destination.mkdir(parents=True, exist_ok=False)
    package = destination / "plugins/gsd"
    shutil.copytree(FIXTURE, package, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    for name in (".codex-plugin", ".claude-plugin", "assets"):
        shutil.copytree(source / name, package / name)
    shutil.copyfile(source / "LICENSE", package / "LICENSE")
    for folder, catalog in ((".claude-plugin", ".claude-plugin/marketplace.json"),
                            (".codex-plugin", ".agents/plugins/marketplace.json")):
        path = package / folder / "plugin.json"
        manifest = json.loads(path.read_bytes())
        manifest["version"] = "0.1.1-test.1"
        manifest["description"] = "GSD historical hooks for regression tests."
        if "interface" in manifest:
            manifest["interface"]["displayName"] = "GSD (test fixture)"
        path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
        data = json.loads((ROOT / catalog).read_bytes())
        data["name"] = "gsd-guarded"
        data["plugins"] = [p for p in data["plugins"] if p["name"] == "gsd"]
        if "description" in data:
            data["description"] = data["plugins"][0]["description"] = manifest["description"]
        if "interface" in data:
            data["interface"]["displayName"] = "GSD (test fixture)"
        (destination / catalog).parent.mkdir(parents=True)
        (destination / catalog).write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    return package
