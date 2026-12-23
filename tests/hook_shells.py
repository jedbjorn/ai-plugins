"""Run a plugin's shipped hook commands the way Claude Code and Codex start them on this system."""

import json
import os
from pathlib import Path
import subprocess


def shells(rule, codex):
    command = rule["command"]
    if os.name != "nt":
        return [] if rule.get("shell") == "powershell" else [["sh", "-c", command]]
    powershell = ["powershell", "-NoProfile", "-NonInteractive", "-Command"]
    if codex:
        command = rule["commandWindows"]
        return [f'cmd /C "{command}"', [*powershell, command]]
    if rule.get("shell") == "powershell":
        return [[*powershell, command]]
    return [[str(Path(os.environ["ProgramFiles"], "Git/bin/bash.exe")), "-c", command]]


def answers(plugin, event, env, wanted=lambda command: True):
    """What every matching command says to this event, and how often one was started."""
    for file, root in (("hooks.json", "CLAUDE_PLUGIN_ROOT"), ("codex.json", "PLUGIN_ROOT")):
        for group in json.loads((plugin / "hooks" / file).read_bytes())["hooks"]["PostToolUse"]:
            for rule in filter(lambda rule: wanted(rule["command"]), group["hooks"]):
                for start in shells(rule, file == "codex.json"):
                    done = subprocess.run(start, env=dict(env, **{root: str(plugin)}), input=json.dumps(event).encode(),
                                          capture_output=True, timeout=40)
                    if done.returncode or done.stderr:
                        raise AssertionError(f"{file} {start}: {done.returncode} {done.stderr.decode(errors='replace')}")
                    yield json.loads(done.stdout) if done.stdout.strip() else None
