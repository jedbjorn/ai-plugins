"""Small adapters for host-owned lifecycle events. Models cannot call approval commands."""

import json
import os
from pathlib import Path
import select
import shlex
import shutil
import subprocess
import termios
import tomllib

from .files import PLUGIN, need, parse, text

ROUTING = (
    "GSD main chat. For a new request only, count distinct user-visible steps, excluding tool calls. "
    "Offer GSD once for moderate complexity, delicate constraints or >4 steps. Use gsd:coordinator "
    "for the combined offer and scope question, explicit GSD, or setup. Leave routine one-offs alone. "
    "Respect a decline. Follow-ups continue their phase. Never treat this reminder as consent."
)
BRIDGE = PLUGIN / "tools/gsd.py"
READER = "gsd-reader"


def context(event, content):
    if not isinstance(content, str):
        content = "GSD host receipt " + json.dumps(content, ensure_ascii=False)
    return {"hookSpecificOutput": {"hookEventName": event["hook_event_name"],
                                    "additionalContext": content}}


def deny(reason):
    return {"hookSpecificOutput": {"hookEventName": "PreToolUse",
                                    "permissionDecision": "deny", "permissionDecisionReason": reason}}


def actor(event):
    return event.get("agent_id") or event.get("subagent_id")


def main_event(event):
    return (not actor(event) and not event.get("agent_type") and
            not str(event.get("prompt", "")).lstrip().startswith((
                "<task-notification", "<teammate-message", "<subagent_notification",
                "<system-reminder", "<scheduled-task")) and
            event.get("source") in {None, "user"} and event.get("origin") in {None, "user"} and
            event.get("role") in {None, "user"} and not any(event.get(k) for k in (
                "is_automated", "scheduled", "schedule_id", "sender", "parent_session_id",
                "from_agent", "is_meta", "background", "is_replay")))


def request(event):
    if event.get("tool_name") != "Bash":
        return None
    command = event.get("tool_input", {}).get("command", "").strip()
    if not command.startswith("python3 -IB ") or "/tools/gsd.py" not in command:
        return None
    parts = command.splitlines()
    need(len(parts) >= 3 and parts[-1] == "GSD" and parts[0].endswith(" <<'GSD'") and
         "GSD" not in parts[1:-1] and shlex.split(parts[0][:-8]) == ["python3", "-IB", str(BRIDGE)],
         "Use the exact quoted GSD request format from the coordinator skill.")
    return parse("\n".join(parts[1:-1]))


def installation(host):
    """Check actual hook origin, never an identity string supplied by a model."""
    key = "CLAUDE_PLUGIN_" if host == "claude" else "PLUGIN_"
    need(host in {"codex", "claude"} and os.environ.get(key + "ROOT") == str(PLUGIN),
         "The GSD hook must run from the installed plugin.")
    parent = Path("/proc", str(os.getppid()))
    actual = (parent / "exe").resolve(strict=True)
    path = shutil.which(host)
    trusted = {Path(path).resolve()} if path else set()
    if host == "codex":
        home = Path(os.environ.get("CODEX_HOME", str(Path.home() / ".codex")))
        trusted.add((home / "packages/app-server-daemon/current/bin/codex").resolve())
    need(actual in trusted, "The current layout cannot verify the local host process.")
    data = Path(os.environ[key + "DATA"])
    need(data.is_absolute() and data == data.resolve() and data.is_relative_to(Path.home().resolve()),
         "Private plugin storage is missing or redirected.")
    return data / "coordinator"


def role_body(role, host):
    source = (PLUGIN / "skills" / role / "SKILL.md").read_text()
    pieces = source.split("\n---\n", 1)
    need(len(pieces) == 2 and pieces[0].startswith("---\nname: " + role + "\n") and text(pieces[1]),
         f"Invalid {role} skill.")
    if host == "claude":
        definition = (PLUGIN / "agents" / (role + ".md")).read_text()
        need(definition.startswith("---\nname: " + role + "\n") and
             definition.endswith(f"\ntools: Read\nomitClaudeMd: true\nskills:\n  - gsd:{role}\n---\n"),
             "The selected Claude role cannot prove single-skill, read-only startup.")
    return pieces[1]


def codex_writes(entries, home):
    """Keep control files outside all roots writable by the parent sandbox."""
    tmp = os.environ.get("TMPDIR")
    special = {"slash_tmp": "/tmp", "tmpdir": tmp or "/tmp"}
    protected = [home, PLUGIN, Path(os.environ.get("PLUGIN_DATA", home))]
    for entry in entries:
        if entry["access"] in {"read", "none"}:
            continue
        path = entry["path"]
        root = path.get("path") if path.get("type") == "path" else special.get(path.get("value", {}).get("kind"))
        need(root and entry["access"] == "write" and Path(root).is_absolute(),
             "Unknown Codex workspace permissions. No protected work was started.")
        writable = Path(root).resolve()
        need(all(not p.resolve().is_relative_to(writable) and not writable.is_relative_to(p.resolve())
                 for p in protected),
             "Codex can write to GSD's installation or data. Keep those outside writable roots.")


def codex_reader(folders):
    """Check the dedicated tool-limited native profile and reject name collisions."""
    expected = PLUGIN / "native" / (READER + ".toml")
    installed = folders[0] / "agents" / expected.name
    valid = installed.is_file() and installed.resolve() == installed and installed.read_bytes() == expected.read_bytes()
    if not valid:
        return False
    for folder in folders:
        for definition in (folder / "agents").glob("*.toml"):
            if definition != installed:
                need(tomllib.loads(definition.read_text()).get("name") != READER,
                     "Another Codex agent overrides the protected GSD profile.")
    return True


def codex_profile(event, child=None):
    """Require the actual current turn's effective sandbox. Unknown schema stops handoff."""
    path = event.get("transcript_path")
    need(path and event.get("turn_id"), "Codex has no verifiable local turn record.")
    context, inherited = None, False
    with open(path, encoding="utf-8") as f:
        first = json.loads(next(f, "{}")).get("payload", {})
        need(first.get("id") == (child or event["session_id"]) and
             (not child or first.get("parent_thread_id") == event["session_id"]),
             "This is not the expected Codex thread.")
        for line in f:
            if '# AGENTS.md instructions for ' in line and '"type":"response_item"' in line:
                inherited = True
            if '"turn_context"' in line:
                item = json.loads(line)
                if item["type"] == "turn_context":
                    context = item["payload"]
    need(context and context.get("turn_id") == event["turn_id"], "Codex has no current permission record.")
    profile = context.get("permission_profile") or {}
    fs = profile.get("file_system", {})
    mode = context.get("sandbox_policy", {}).get("type")
    need(context.get("approval_policy") == "never" and mode in {"read-only", "workspace-write"} and
         profile.get("network") == "restricted" and fs.get("type") == "restricted" and fs.get("entries"),
         "GSD needs a restricted Codex sandbox with approvals set to never and restricted network.")
    home = Path(os.environ.get("CODEX_HOME", str(Path.home() / ".codex")))
    cwd = Path(event["cwd"])
    codex_writes(fs["entries"], home)
    need(context.get("multi_agent_version") not in {"disabled", "off"}, "Native delegation is disabled.")
    folders = [home, *(p / ".codex" for p in (cwd, *cwd.parents))]
    reader = codex_reader(folders)
    if mode == "workspace-write":
        need(reader, "Install the gsd-reader native profile once to keep ordinary Codex edits available.")
    else:
        need(all(e["access"] in {"read", "none"} for e in fs["entries"]),
             "Codex reported contradictory write permissions.")
    if child and reader:
        need(first.get("agent_role") == READER, "Codex did not start the protected native GSD profile.")
    for folder in folders:
        config = folder / "config.toml"
        if config.is_file():
            conf = tomllib.loads(config.read_text())
            need(not any(s.get("enabled", True) for s in conf.get("mcp_servers", {}).values()),
                 "Codex has additional MCP servers whose write access GSD cannot verify.")
            need(conf.get("features", {}).get("multi_agent", True) and conf.get("agents", {}).get("enabled", True),
                 "Native delegation is disabled.")
            need(READER not in conf.get("agents", {}), "Another Codex agent overrides the GSD profile.")
    result = {"ordinary_file_edits": mode == "workspace-write"}
    if reader:
        result["agent_type"] = READER
    if inherited or any((p / name).is_file() for p in [home, cwd, *cwd.parents]
                        for name in ("AGENTS.md", "AGENTS.override.md")):
        result["host_context"] = ("Codex can also load AGENTS.md for both workers, including any "
                                  "communication addendum. It cannot isolate that context per worker.")
    return result


def safety(host, event, child=None):
    capabilities = {}
    if host == "codex":
        capabilities = codex_profile(event, child)
    else:
        need(event.get("permission_mode") != "bypassPermissions", "Claude is running with unrestricted permissions.")
    for role in ("implementation", "review"):
        role_body(role, host)
    cmd = Path("/proc", str(os.getppid()), "cmdline").read_bytes().split(b"\x00")
    need(b"--no-subagents" not in cmd and b"--bare" not in cmd, "Independent agents or hooks are disabled.")
    return capabilities


def agent_request(host, event, marker, role):
    args = event["tool_input"]
    if host == "claude":
        need(event["tool_name"] == "Agent" and args.get("subagent_type") == "gsd:" + role and
             args.get("prompt") == marker and args.get("run_in_background") is False and
             set(args) <= {"prompt", "description", "subagent_type", "model", "effort", "run_in_background"},
             "Use the named fresh GSD agent with only its assignment marker.")
        return "gsd:" + role
    need(event["tool_name"] == "spawn_agent" and args.get("message") == marker and
         (args.get("fork_context") is False or args.get("fork_turns") == "none") and
         not args.get("fork_context") and args.get("fork_turns", "none") == "none" and
         set(args) <= {"message", "agent_type", "fork_context", "fork_turns", "model", "reasoning_effort", "task_name"},
         "Use a fresh Codex subagent without parent context, with only its assignment marker.")
    return args.get("agent_type", "default")


def allow_read(event, paths):
    tool, args = event.get("tool_name"), event.get("tool_input", {})
    if tool in {"Read", "view_image"}:
        return args.get("file_path", args.get("path")) in paths
    if tool == "Bash":
        command = args.get("command", "")
        return any(command == "/usr/bin/cat -- " + shlex.quote(p) for p in paths)
    return False


def image_observed(event):
    """The host must report a completed image read, not only an attempted command."""
    data = event.get("tool_response")
    if isinstance(data, dict):
        return data.get("type") in {"image", "input_image"} and not data.get("is_error")
    if isinstance(data, list):
        return any(isinstance(v, dict) and v.get("type") in {"image", "input_image"} for v in data)
    return False


def terminal():
    """Only use a foreground line terminal. Never compete with a host's raw-mode UI."""
    try:
        fd = os.open("/dev/tty", os.O_RDWR | os.O_NOCTTY | os.O_NONBLOCK)
    except OSError:
        return None
    try:
        if os.isatty(fd) and os.tcgetpgrp(fd) == os.getpgrp() and termios.tcgetattr(fd)[3] & termios.ICANON:
            return fd
    except OSError:
        pass
    os.close(fd)
    return None


def desktop():
    if os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY"):
        return shutil.which("zenity", path=os.defpath)
    return None


def confirmation_available():
    if desktop():
        return "desktop confirmation"
    fd = terminal()
    if fd is not None:
        os.close(fd)
        return "terminal confirmation"
    return "no local confirmation available"


def local_prompt(message):
    """Only the host hook after the exact message can request this confirmation."""
    safe = "".join(c if c.isprintable() or c == "\n" else ascii(c)[1:-1] for c in message)
    prompt = desktop()
    if prompt:
        try:
            result = subprocess.run([prompt, "--question", "--no-markup", "--title=GSD", "--default-cancel",
                                     "--text=" + safe], timeout=70, capture_output=True)
        except subprocess.TimeoutExpired:
            return False
        return result.returncode == 0
    fd = terminal()
    need(fd is not None, "This host cannot prove the sender. No local confirmation is available. Nothing accepted.")
    try:
        # A fresh challenge binds the answer to this terminal and this still-pending preview.
        import secrets
        code = secrets.token_hex(2)
        os.write(fd, ("\nGSD\n" + safe + "\nType " + code + " to confirm or Enter to keep pending: ").encode())
        ready, _, _ = select.select([fd], [], [], 70)
        return bool(ready) and os.read(fd, 128).strip() == code.encode()
    finally:
        os.close(fd)
