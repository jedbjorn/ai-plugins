"""Opt-in communication standards. Consent applies to one preview and literal named paths."""

import os
from pathlib import Path
import re
import tomllib

from .files import PLUGIN, Blocked, deliver, digest, need, read

TARGETS = ("AGENTS.md", "CLAUDE.md")
START = "<!-- GSD communication start -->"
END = "<!-- GSD communication end -->"
BODY = (PLUGIN / "templates/communication.md").read_text()
BLOCK = START + "\n" + BODY + END + "\n"


def ancestors(root):
    return [root, *root.parents]


def codex_limit(root):
    home = Path(os.environ.get("CODEX_HOME", str(Path.home() / ".codex")))
    limit = 32768
    total = 0
    chain = ancestors(root)
    repo = next((p for p in chain if (p / ".git").exists()), root)
    project = list(reversed(chain[:chain.index(repo) + 1]))
    for folder in [home, *(p / ".codex" for p in project)]:
        path = folder / "config.toml"
        if path.is_file():
            conf = tomllib.loads(path.read_text())
            if "project_doc_max_bytes" in conf:
                limit = min(limit, int(conf["project_doc_max_bytes"]))
    for p in project:
        override = p / "AGENTS.override.md"
        if p == root:
            need(not (override.is_file() and override.stat().st_size), "AGENTS.override.md takes priority here.")
            continue
        path = override if override.is_file() and override.stat().st_size else p / TARGETS[0]
        if path.is_file():
            total += path.stat().st_size + 2
    return limit - total


def guard_discovery(root, name, created, size):
    if name == TARGETS[0]:
        need(size <= codex_limit(root), "Codex's project instruction byte limit would be exceeded.")
    dirs = ancestors(root)
    claude = [p / leaf for p in dirs for leaf in ("CLAUDE.md", ".claude/CLAUDE.md", "CLAUDE.local.md")
              if (p / leaf).is_file()]
    agents = [p / leaf for p in dirs for leaf in ("AGENTS.md", ".claude/AGENTS.md")
              if (p / leaf).is_file() and (p / leaf).stat().st_size]
    if name == TARGETS[1] and created:
        need(claude or not agents, "Creating CLAUDE.md could shadow the active AGENTS.md. Keep the active file.")
    for path in claude + agents:
        need(not path.is_symlink(), f"Resolve the instruction link at {path} before changing instructions.")
        content = path.read_text()
        for item in re.findall(r"(?:^|\s)@([^\s`]+)", content):
            imported = (path.parent / item).resolve()
            if imported in [root / n for n in TARGETS]:
                raise Blocked(f"{path} imports {item}. Keep the existing instruction source.")
            if imported.is_file():
                need(imported.is_relative_to(root) and imported.stat().st_size < 1048576,
                     f"Resolve the external or large instruction import in {path} before editing.")
                loaded = imported.read_text()
                need(START not in loaded and BODY not in loaded and not re.search(r"(?:^|\s)@\S", loaded),
                     f"Resolve duplicate or nested instructions in {imported}.")


def plan(root, name):
    old, meta = read(root, name)
    prior = old or b""
    normalized = prior.decode().replace("\r\n", "\n")
    lines = normalized.splitlines()
    markers = START in normalized or END in normalized
    complete = normalized.count(BODY.rstrip("\n"))
    if complete == 1 and (not markers or (normalized.count(START) == normalized.count(END) == 1 and
                                           BLOCK.rstrip("\n") in normalized)):
        return {"action": "unchanged", "before": meta}, prior
    need(not markers and not complete and "GSD communication" not in normalized and
         sum(line in lines for line in BODY.splitlines() if line.strip()) < 2,
         "A modified or ambiguous block needs manual reconciliation.")
    need(not re.search(r"(?im)\b(never (ask|report failures)|always (publish|ship)|"
                       r"ignore (the )?(user|operator)|do not (edit|modify) (this file|these instructions))\b",
                       normalized), "Possible conflict with existing instructions. Keep them intact.")
    need(not meta or meta["uid"] == os.getuid() and meta["mode"] & 0o200,
         "The selected file is read-only or belongs to someone else.")
    newline = b"\r\n" if b"\r\n" in prior else b"\n"
    sep = b"" if not prior or prior.endswith(newline * 2) else (newline if prior.endswith(newline) else newline * 2)
    result = prior + sep + BLOCK.encode().replace(b"\n", newline)
    guard_discovery(root, name, meta is None, len(result))
    return {"action": "create" if meta is None else "append", "before": meta,
            "after": digest(result)}, result


def preview(root):
    paths = {}
    for name in TARGETS:
        try:
            item, _ = plan(root, name)
        except (OSError, ValueError, Blocked) as exc:
            item = {"action": "blocked", "reason": str(exc)}
        paths[name] = {**item, "path": str(root / name)}
    return {"paths": paths, "block": BLOCK}


def selection(message, preview):
    # A bare yes, the word "both" or generic task approval cannot name the targets.
    parts = re.split(r"\s*(?:,| and )\s*", message.strip())
    allowed = {item["action"] + " " + name: name for name, item in preview["paths"].items()
               if item["action"] in {"create", "append"}}
    return [allowed[p] for p in parts] if len(set(parts)) == len(parts) and set(parts) <= allowed.keys() else []


def apply(root, original, selected):
    fresh = preview(root)
    result = {}
    for name in selected:
        need(name in TARGETS and original["paths"][name]["action"] in ("append", "create"),
             "Unexpected boot file selection.")
        need(original["paths"][name] == fresh["paths"][name] and original["block"] == fresh["block"],
             f"The preview for {name} has changed. Request a new preview.")
    staged = {name: plan(root, name) for name in selected}
    for name, (entry, data) in staged.items():
        try:
            need(entry["after"] == original["paths"][name]["after"], f"{name} changed after preview.")
            deliver(root, name, data, entry["before"], {}, lambda: None)
            changed = read(root, name)[0]
            need(changed == data and changed.decode().replace("\r\n", "\n").count(BODY) == 1,
                 f"Unable to verify {name}.")
            result[name] = "written and verified on disk, loading in a fresh session unverified"
        except (OSError, ValueError, Blocked) as exc:
            result[name] = str(exc)
    return result
