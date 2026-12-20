"""Build a separate local Linux marketplace for GSD's optional protected workflow."""

import argparse
import json
from pathlib import Path
import shutil
import sys

ROOT = Path(__file__).resolve().parents[1]


def prepare(destination):
    if sys.platform != "linux":
        raise RuntimeError("The optional protected hook adapter needs Linux. Use standard GSD on this host.")
    source = ROOT / "plugins/gsd"
    if destination.resolve().is_relative_to(source):
        raise RuntimeError("Choose a separate persistent directory outside the plugin.")
    destination.mkdir(parents=True, exist_ok=False)
    package = destination / "plugins/gsd"
    ignore_cache = shutil.ignore_patterns("__pycache__", "*.pyc")

    def select(folder, names):
        exclude = ignore_cache(folder, names)
        if Path(folder) == source:
            exclude.update({"skills", "agents", "hooks", "guarded", "README.md"})
        return exclude

    shutil.copytree(source, package, ignore=select)
    shutil.copytree(source / "guarded", package, ignore=ignore_cache, dirs_exist_ok=True)
    for folder, catalog in ((".claude-plugin", ".claude-plugin/marketplace.json"),
                            (".codex-plugin", ".agents/plugins/marketplace.json")):
        path = package / folder / "plugin.json"
        manifest = json.loads(path.read_bytes())
        manifest["version"] += "-guarded.1"
        manifest["description"] = "Protected Linux GSD with verified hooks, a local prompt and read-only workers."
        if "interface" in manifest:
            manifest["interface"]["displayName"] = "GSD (protected Linux)"
        path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
        data = json.loads((ROOT / catalog).read_bytes())
        data["name"] = "gsd-guarded"
        data["plugins"] = [p for p in data["plugins"] if p["name"] == "gsd"]
        if "description" in data:
            data["description"] = data["plugins"][0]["description"] = manifest["description"]
        if "interface" in data:
            data["interface"]["displayName"] = "GSD (protected Linux)"
        (destination / catalog).parent.mkdir(parents=True)
        (destination / catalog).write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    return package


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    print(prepare(parser.parse_args().destination))
