"""Host entry point. Run with isolated Python (-IB). No individual task control switches."""

import json
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from gsdlib import host
from gsdlib.storage import Store


def dispatch(event, name):
    home = host.installation(name)
    store = Store(home, name, event["session_id"], Path(event["cwd"]))
    kind = event["hook_event_name"]
    if not store.record.exists():
        if kind == "UserPromptSubmit":
            if event.get("prompt", "").strip() == "approve":
                return {}
            if host.main_event(event):
                return host.context(event, host.ROUTING + ("" if store.prefs.exists() else
                                                          " GSD setup is available on request."))
            return {}
        if kind == "PreToolUse":
            args = event.get("tool_input", {})
            if not isinstance(args, dict):
                return {}
            if (event.get("tool_name") == "Agent" and str(args.get("subagent_type", "")).startswith("gsd:")) or (
                    event.get("tool_name") == "spawn_agent" and str(args.get("message", "")).startswith("GSD ")):
                return host.deny("No pending GSD assignment.")
            if "/tools/gsd.py" not in str(args.get("command", "")):
                return {}
        elif kind != "UserPromptSubmit":
            return {}
    from gsdlib.controller import handle
    return handle(store, event)


if __name__ == "__main__":
    os.umask(0o077)
    payload = json.load(sys.stdin)
    try:
        print(json.dumps(dispatch(payload, sys.argv[1])))
    except Exception as exc:
        reason = "GSD could not verify this action. " + str(exc)
        if payload.get("hook_event_name") == "PreToolUse":
            # A missing adapter must never break unrelated tool use on ordinary turns.
            if host.actor(payload) or "/tools/gsd.py" in str(payload.get("tool_input")) or (
                    payload.get("tool_name") in {"spawn_agent", "Agent"} and
                    any(s in str(payload.get("tool_input")) for s in ("GSD ", "gsd:"))):
                print(json.dumps(host.deny(reason)))
            else:
                print("{}")
        else:
            print(json.dumps({"systemMessage": reason}))
