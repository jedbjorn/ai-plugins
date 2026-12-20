"""Trusted hook state machine. Only native lifecycle events cross role boundaries."""

import json
import os
import re
import secrets
import shutil
import subprocess
import zipfile

from . import addendum, host, task
from .files import Blocked, atomic, key, need, parse, text
from .storage import Snapshots


def marker(state):
    return (f"GSD {state['task']}.{len(state['revisions'])}.{state['attempt']}"
            f"{state.get('launch_suffix', '')} {state['phase']}")


def status(store, state):
    phase = state.get("phase", "idle")
    result = {"phase": phase}
    if "held_reply" in state:
        prior = state["held_reply"]["phase"]
        start = "For an unqualified go-ahead use start to request local confirmation. " if prior == "offer" else ""
        return {**result, "held": prior, "action": "Interpret the entire reply in this turn. " + start +
                "For a purely factual question or neutral acknowledgment use inquiry before answering. "
                "For any change, including a mixed reply, use pause and update the agreement. "
                "For a decline or cancellation use cancel. The hold expires at turn end."}
    if "armed" in state:
        result["launch_pending"] = "If the host failed to launch and no worker exists, request recover."
    elif phase in task.ROLES and "active" not in state:
        result["spawn_with"] = marker(state)
        if "agent_type" in state["capability"]:
            result["agent_type"] = state["capability"]["agent_type"]
    if "active" in state:
        result["waiting_for"] = state["active"]
    if phase in {"ready", "preview"}:
        snap = Snapshots(store, state)
        result["show"] = task.preview(snap)
        result["evidence"] = snap.current()["candidates"][-1]["review"]["checks"]
    if phase == "exhausted":
        result["repairs"] = state["attempt"]
        result["findings"] = state["revisions"][-1]["candidates"][-1]["findings"]
    if phase == "freezing":
        result["recovery"] = "Use recover to retry the already confirmed snapshot."
    if state.get("blocker"):
        result["blocked"] = state["blocker"]
    return result


def event_id(store, event):
    value = event.get("turn_id" if store.host == "codex" else "prompt_id")
    need(text(value), "Cannot bind this event to a host turn.")
    return value


def protected(store, state):
    if "task" in state and state.get("phase") not in {"cleanup", "freezing"}:
        Snapshots(store, state).verify()


def setup(store, event, req):
    need(set(req) <= {"action", "git"} and type(req.get("git", True)) is bool,
         "Use only the optional Git preference.")
    prefs = store.preferences()
    if "git" in req:
        prefs["git"] = req["git"]
        atomic(store.prefs, prefs)
    result = {"trusted_tool_hook": True, "git": bool(prefs["git"] and shutil.which("git", path=os.defpath)),
              "approval": host.confirmation_available()}
    try:
        result.update(host.safety(store.host, event))
        result["delegation"] = "policy check passed, live dispatch still required"
    except (OSError, ValueError, Blocked, KeyError) as exc:
        result["delegation"] = str(exc)
    return result


def command(store, state, event, req, confirm):
    action = req.pop("action", None)
    if action == "setup":
        return setup(store, event, req)
    if action == "status":
        protected(store, state)
        return status(store, state)
    if action in {"inquiry", "start", "cancel"}:
        need(not req, "Reply actions take no arguments. The host supplies the original message.")
        return resolve_reply(store, state, event, action, confirm)
    if action in {"pause", "revise"} and state.get("phase") in {*task.ROLES, "offer", "ready", "preview", "paused"}:
        # A coordinator can always invalidate a result on a scope change. Do this
        # even if drafting or validating the replacement agreement fails.
        unstarted = "draft" in state and "task" not in state
        result = pause(store, state)
        if action == "pause":
            return result
        if unstarted:
            action = "propose"
    if action == "standards":
        need(not state.get("task") and "draft" not in state, "Finish the pending task before boot-file setup.")
        preview = addendum.preview(store.project)
        state["standards"] = {"preview": preview, "shown": False, "event": event_id(store, event)}
        store.save(state)
        return preview
    if action == "recover":
        if state.get("phase") == "freezing":
            host.safety(store.host, event)
            task.freeze_agreement(store, state)
            return status(store, state)
        need(state.get("phase") in task.ROLES and "armed" in state and "active" not in state,
             "Only a launch without a started agent can be recovered.")
        protected(store, state)
        host.safety(store.host, event)
        state.pop("armed")
        state["launch_suffix"] = "." + secrets.token_hex(6)
        store.save(state)
        return status(store, state)
    if action in {"propose", "revise"}:
        protected(store, state)
        capability = host.safety(store.host, event)
        state.pop("standards", None)
        return task.propose(store, state, req, event_id(store, event), action == "revise", capability)
    if action == "spec" and "task" in state:
        protected(store, state)
        return {"spec": Snapshots(store, state).spec.read_text()}
    raise Blocked("Unsupported request. Acceptances are never tool calls.")


def remember(store, value):
    """Deduplicate approval events without recording prompt text."""
    prefs = store.preferences()
    seen = prefs.setdefault("consumed", [])
    entry = key([store.name, value])
    need(entry not in seen, "This approval event has already been processed.")
    seen.append(entry)
    atomic(store.prefs, prefs)


def start(store, state, event, reply, confirm):
    """Only a host-observed reply and trusted local confirmation can start a shown draft."""
    event_key = event_id(store, event)
    need(state.get("phase") == "offer" and state["draft"]["shown"] and text(reply),
         "The current offer was not shown in an earlier turn.")
    capability = host.safety(store.host, event)
    protected(store, state)
    remember(store, event_key)
    task.confirm(store, state, event_key, confirm, capability, reply)
    return status(store, state)


def cancel(store, state):
    if "task" not in state:
        state.clear()
        store.save(state)
        return {"declined": True, "action": "Return to ordinary chat without repeating this offer."}
    store.park(state)
    return {"paused": True, "retained": "Private work and specifications remain.",
            "action": "Return to ordinary chat. New tasks are separate."}


def reply_binding(store, state, held):
    field = "draft" if held["phase"] == "offer" else "preview"
    return key([store.name, held["event"], held["phase"], held.get("reply"), state[field]])


def hold_reply(store, state, event):
    """Keep the original version ineligible while the coordinator interprets this turn."""
    held = {"phase": state["phase"], "event": event_id(store, event)}
    if held["phase"] == "offer":
        need(state["draft"]["shown"], "Show the current offer before interpreting a reply.")
        # Only the start dialog needs the actual reply. Discard it when the turn resolves.
        held["reply"] = event["prompt"]
    held["binding"] = reply_binding(store, state, held)
    state.update(phase="paused", held_reply=held)
    store.save(state)
    return status(store, state)


def resolve_reply(store, state, event, action, confirm):
    held = state.get("held_reply", {})
    need(state.get("phase") == "paused" and held.get("event") == event_id(store, event),
         "No unresolved user reply in this turn.")
    need(held["binding"] == reply_binding(store, state, held), "The offer or preview changed.")
    if action == "cancel":
        return cancel(store, state)
    need(action != "start" or held["phase"] == "offer", "A preview cannot authorize a task start.")
    protected(store, state)
    if held["phase"] == "preview":
        need(state["preview"]["binding"] == task.binding(Snapshots(store, state)),
             "The reviewed preview changed.")
    state.pop("held_reply")
    state["phase"] = held["phase"]
    store.save(state)
    if action == "start":
        return start(store, state, event, held["reply"], confirm)
    return status(store, state)


def single_clause(message):
    """Keep punctuation and clause boundaries intact until the whole reply is classified."""
    return not re.search(r"[?!;:,。？！、，\n\r]|\.(?:\s|$)|[—–]|\b(?:and|but|then|also|instead|except|plus)\b",
                         message.rstrip("?.!。？！"), re.I)


def inquiry(message):
    """Conservative fast path. Other languages and unclear turns go to the coordinator."""
    parts = re.split(r"(?<=[?？])\s+", message)
    if len(parts) > 1:
        return all(part.endswith(("?", "？")) and inquiry(part) for part in parts)
    if not single_clause(message):
        return False
    phrase = " ".join(message.casefold().split())
    if re.fullmatch(r"(?:status|progress|any update|(?:please )?show (?:me )?(?:the )?"
                    r"(?:full )?(?:spec(?:ification)?|original|preview|result))[?.!]?", phrase):
        return True
    if not phrase.endswith("?"):
        return False
    # Accept only one factual question or inspection request. A modal addressed
    # to the worker could instead be a polite request for changes.
    return bool(re.fullmatch(
        r"(?:(?:what|which|who|why|how|where|when|did|does|is|are|has|have|was|were)\b"
        r"(?! (?:if|about|it possible|not|don't)\b)|"
        r"(?:can|could|would|may) (?:you|i|we) (?:tell|explain|show|see|view|know|clarify|"
        r"confirm|inspect|review|double-check|(?:take|have) (?:a |another |one )?(?:closer )?look)\b)"
        r"[^?]*\?", phrase))


def reply_kind(message):
    """Fast paths only. An unfamiliar reply is resolved in the coordinator's current turn."""
    normalized = " ".join(re.sub(r"[,!。.！]+", " ", message.casefold()).split())
    if re.fullmatch(r"(?:(?:please|kindly|can you|could you|would you) )*"
                    r"(?:cancel|stop|drop|abandon|skip|never ?mind|forget)"
                    r"(?: (?:this|the|that|my|current|pending|entire|whole|gsd|it|task|job|request|work|one|"
                    r"working|on|now|for|please|thanks|thank you))*\??", normalized):
        return "no"
    if normalized in {"yes", "yes please", "yes go ahead", "yes proceed", "please do", "sure",
                      "sure please", "go ahead", "please go ahead", "go for it", "sounds good", "proceed",
                      "please proceed", "yes let's do that", "absolutely", "ok", "okay", "oui", "oui merci",
                      "oui s'il vous plaît", "vas-y", "sí", "sí por favor", "ja", "sim", "sì"}:
        return "yes"
    if normalized in {"cancel", "stop", "no", "no thanks", "no thank you", "decline", "skip",
                      "no please", "just do it normally", "do it normally", "normal chat",
                      "no just do it normally", "no please just do the work", "non", "non merci", "nein", "no gracias"}:
        return "no"
    if inquiry(message):
        return "status"
    return "other"


def explicit_change(message):
    """Reject clear edit directives even when appended to a question or acknowledgment."""
    return bool(re.search(
        r"(?:^|[.?!;:。？！\n—–]|\b(?:but|then)\b|\b(?:could|would|can|will) you\b|"
        r"\b(?:would|do) you mind\b|\b(?:please|kindly|let['’]s)\b)\s*"
        r"(?:(?:please|kindly|do|let['’]s)\s+)*"
        r"(?:chang(?:e|ing)|replac(?:e|ing)|edit|revise|make|mov(?:e|ing)|add|remove|delete|set|"
        r"correct|update|rewrite|switch|fix|keep|use)\b", message, re.I))


def pause(store, state):
    if "task" not in state:
        state.clear()
        store.save(state)
        return {"phase": "clarify", "action": "The old offer expired. Propose only a changed scope."}
    state["phase"] = "paused"
    for k in ("active", "armed", "preview", "draft", "held_reply"):
        state.pop(k, None)
    store.save(state)
    return {"phase": "paused", "action": "Clarify the change and use revise. The previous version cannot be accepted."}


def submitted(store, state, event, confirm):
    event_key = event_id(store, event)
    message = event["prompt"].strip()
    if "held_reply" in state:
        need(event_key not in state["turns"], "This is an earlier turn. No consent was inferred.")
        pause(store, state)
        if not state and message != "approve":
            return host.ROUTING
    phase = state.get("phase", "idle")
    if phase != "idle":
        seen = state.setdefault("turns", [])
        need(event_key not in seen, "This is an earlier turn. No consent was inferred.")
        seen.append(event_key)
        store.save(state)
    if event.get("attachments"):
        if "task" in state and phase not in {"saving", "cleanup", "freezing"}:
            pause(store, state)
        elif phase == "offer":
            state.clear()
            store.save(state)
        return {"action": "Check the attached data for a scope change. No consent was inferred."}
    if "standards" in state:
        proposal = state.pop("standards")
        store.save(state)
        selected = addendum.selection(message, proposal["preview"])
        if selected and proposal["shown"] and event_key != proposal["event"]:
            remember(store, event_key)
            paths = [str(store.project / n) for n in selected]
            if confirm("Confirm the boot-file selection you sent in this chat.\n" + "\n".join(paths)):
                return {"instructions": addendum.apply(store.project, proposal["preview"], selected)}
        return {"instructions": "No files changed."}
    if message == "approve":
        remember(store, event_key)
        need(phase == "preview" and event_key != state["preview"]["event"], "No eligible earlier preview.")
        host.safety(store.host, event)
        protected(store, state)
        snap = Snapshots(store, state)
        preview = task.preview(snap)
        binding = task.binding(snap)
        need(state["preview"]["binding"] == binding, "The preview changed. No acceptance recorded.")
        display = preview.get("chat") or "\n".join(
            f"{'Replace' if item['replace'] else 'Save'} {item['destination']}" for item in preview["files"])
        need(confirm("Did you type approve for this exact review in the main chat?\n\n" +
                     display + "\n\nAccept this result and clear its temporary copies?"),
             "Approval not confirmed. The preview remains pending.")
        state.update(phase="saving", accepted=binding, journal={})
        store.save(state)
        return task.finish(store, state)
    if phase in {"saving", "cleanup"}:
        if message == "retry":
            host.safety(store.host, event)
            return task.finish(store, state)
        return {"pending": phase, "saved": [p for p, r in state["journal"].items() if r.get("saved")],
                "recovery": "The user can reply retry to finish this accepted result."}
    if phase == "freezing" and message.casefold().rstrip(".!") == "retry":
        host.safety(store.host, event)
        task.freeze_agreement(store, state)
        return status(store, state)
    reply = reply_kind(message)
    if phase == "offer" and reply == "yes":
        return start(store, state, event, event["prompt"], confirm)
    if reply == "no":
        return cancel(store, state)
    if phase == "offer":
        if reply == "status":
            return {"phase": "offer", "action": "Answer the question without repeating the offer."}
        return hold_reply(store, state, event)
    if phase in {*task.ROLES, "preview", "ready"}:
        if explicit_change(message):
            return pause(store, state)
        if phase == "preview" and (re.fullmatch(r"""[\s'"`‘’“”>*_]*approved?[\s'"`‘’“”*_!.]*""", message, re.I)
                                   or re.fullmatch(r"(?:yes[, ]+)?looks good[!.]?", message, re.I)):
            return {"phase": phase, "action": "No approval recorded."}
        if reply != "status":
            return hold_reply(store, state, event) if phase == "preview" else pause(store, state)
        return {**status(store, state), "action": "Answer an inquiry normally. If any part changes the work, "
                "use pause or revise before replying."}
    return status(store, state)


def stop(store, state, event):
    message = event.get("last_assistant_message") or ""
    if "held_reply" in state:
        if state["held_reply"]["event"] == event_id(store, event):
            pause(store, state)
        return {}
    if "standards" in state:
        proposal = state["standards"]
        preview = proposal["preview"]
        proposal["shown"] = (addendum.BLOCK.rstrip() in message and all(
            path["path"] in message and path["action"] in message for path in preview["paths"].values()))
        store.save(state)
    elif state.get("phase") == "offer":
        current = state["draft"]
        if current["shown"]:
            return {}
        current["shown"] = current["agreement"]["offer"].strip() == message.strip()
        store.save(state)
        if not current["shown"] and not event.get("stop_hook_active"):
            return {"decision": "block", "reason": "Show just the approved offer text verbatim or update the draft."}
    elif state.get("phase") == "ready":
        protected(store, state)
        try:
            task.show(Snapshots(store, state), message, event_id(store, event))
            store.save(state)
        except Blocked as exc:
            if not event.get("stop_hook_active"):
                return {"decision": "block", "reason": str(exc)}
    return {}


def start_agent(store, state, event):
    armed = state.get("armed")
    if not armed or armed["type"] != event.get("agent_type"):
        return {}
    agent = event["agent_id"]
    capability = host.safety(store.host, event, agent)
    need(capability.get("agent_type") == state["capability"].get("agent_type"),
         "The native worker profile changed. No task data was delegated.")
    snap = Snapshots(store, state)
    snap.verify()
    role = state["phase"]
    data = task.packet(snap, role, agent)
    encoded = json.dumps(data, ensure_ascii=False)
    authorized = [item["path"] for group in ("baseline", "files") for item in data.get(group, {}).values()]
    pages = [p for proof in data.get("proofs", {}).values() for p in proof["pages"]]
    authorized.extend(pages)
    if len(encoded.encode()) > 6000 and store.host == "claude":
        file = snap.folder / (data["assignment"] + ".json")
        file.write_text(encoded)
        file.chmod(0o400)
        authorized.append(str(file))
        snap.capture([file])
        data = {"assignment": data["assignment"], "role": role, "packet_file": str(file)}
    assignment = state["agents"][agent]
    assignment.update(paths=authorized, packet=data, type=armed["type"], marker=marker(state), unseen=pages)
    state.pop("armed")
    store.save(state)
    if store.host == "codex":
        return host.context(event, host.role_body(role, store.host))
    return host.context(event, {"task_data": data})


def agent_event(store, state, event):
    agent = host.actor(event)
    record = state["agents"][agent]
    kind = event["hook_event_name"]
    if kind == "PreToolUse":
        if agent == state.get("active") and host.allow_read(event, record["paths"]):
            if store.host == "codex":
                host.safety(store.host, event, agent)
            return {}
        return host.deny("GSD agents have read-only access to assigned files alone.")
    if state.get("active") != agent:
        return {}
    need(event.get("agent_type") == record["type"], "Role changed.")
    if kind == "PostToolUse" and host.image_observed(event):
        args = event["tool_input"]
        path = args.get("file_path", args.get("path"))
        if path in record["unseen"]:
            record["unseen"].remove(path)
            store.save(state)
        return {}
    if kind == "UserPromptSubmit" and store.host == "codex":
        need(event.get("prompt") == record["marker"], "Unexpected messages cannot change a GSD assignment.")
        host.safety(store.host, event, agent)
        protected(store, state)
        return host.context(event, {"task_data": record["packet"]})
    if kind == "SubagentStop":
        protected(store, state)
        raw = (event.get("last_assistant_message") or "").strip()
        if raw.startswith("```json\n") and raw.endswith("\n```"):
            raw = raw[8:-4]
        report = parse(raw)
        need(report.get("verdict") != "pass" or not record["unseen"],
             "The reviewer did not view every rendered page. Nothing was accepted.")
        task.report_result(Snapshots(store, state), agent, report)
        record.pop("packet", None)
        store.save(state)
    return {}


def submit_tool(store, state, event, req, confirm):
    if req is not None:
        return host.context(event, command(store, state, event, req, confirm))
    tool = event.get("tool_name")
    protected_run = "held_reply" in state or state.get("phase") in {
        "implementation", "review", "ready", "preview", "saving", "cleanup"}
    if tool not in {"Agent", "spawn_agent"}:
        if store.host == "codex" and tool in {
                "multi_agent_v1wait_agent", "multi_agent_v1close_agent", "wait_agent", "close_agent"}:
            args = event.get("tool_input", {})
            # Codex returns the native ID before the asynchronous SubagentStart
            # callback. Waiting is read-only and can race that first callback.
            if tool.endswith("wait_agent"):
                return {}
            target = args.get("target")
            need(not protected_run or (target in state["agents"] and target != state.get("active")),
                 "Wait only for assigned agents. Close them after their result.")
            return {}
        if tool == "Skill" and event.get("tool_input", {}).get("skill") == "gsd:coordinator":
            return {}
        if tool == "Bash" and protected_run:
            skill = host.PLUGIN / "skills/coordinator"
            if host.allow_read(event, [str(skill / name) for name in (
                    "SKILL.md", "references/requests.md", "references/setup.md", "references/routing.md")]):
                return {}
        if protected_run and tool not in {"Read", "Glob", "Grep", "view_image", "wait_agent", "close_agent",
                                          "list_agents", "list_agent_models", "update_plan", "message_user",
                                          "request_user_input", "request_user_input_async", "send_message_to_user_async"}:
            return host.deny("GSD is active. Use only its coordinator requests or pause the task before other work.")
        return {}
    args = event["tool_input"]
    tag = args.get("message", args.get("prompt", ""))
    if not (str(tag).startswith("GSD ") or str(args.get("subagent_type", "")).startswith("gsd:")):
        if protected_run:
            return host.deny("GSD requires a fresh assigned role.")
        return {}
    need(state.get("phase") in task.ROLES and not state.get("active") and not state.get("armed"),
         "There is no available GSD assignment.")
    need(host.safety(store.host, event) == state["capability"],
         "Host permissions or boot context changed. Reconfirm the task before delegating.")
    protected(store, state)
    role = state["phase"]
    kind = host.agent_request(store.host, event, marker(state), role)
    required = state["capability"].get("agent_type")
    need(not required or kind == required, "Use only the dedicated gsd-reader native profile.")
    state["armed"] = {"type": kind, "role": role}
    store.save(state)
    return {}


def handle(store, event, confirm=host.local_prompt):
    kind = event["hook_event_name"]
    req = host.request(event) if kind == "PreToolUse" and not host.actor(event) else None
    if req and req.get("action") == "setup":
        store.initialize()
    if not store.prefs.exists():
        if req:
            return host.context(event, {"blocked": "Run GSD setup first."})
        if kind == "UserPromptSubmit" and host.main_event(event):
            return host.context(event, host.ROUTING + " GSD setup is available on request.")
        return {}
    with store.lock():
        state = store.load()
        agent = host.actor(event)
        try:
            if kind == "SubagentStart":
                return start_agent(store, state, event)
            if agent and agent in state.get("agents", {}):
                return agent_event(store, state, event)
            if not host.main_event(event):
                return {}
            if kind == "PreToolUse":
                return submit_tool(store, state, event, req, confirm)
            if kind == "UserPromptSubmit":
                if state or event.get("prompt", "").strip() == "approve":
                    return host.context(event, submitted(store, state, event, confirm))
                return host.context(event, host.ROUTING)
            if kind == "Stop":
                return stop(store, state, event)
        except (Blocked, ValueError, KeyError, TypeError, OSError, subprocess.SubprocessError,
                zipfile.BadZipFile) as exc:
            if kind == "PreToolUse":
                return host.deny(str(exc))
            if kind in {"SubagentStop", "SubagentStart"} or agent:
                state["blocker"] = str(exc) or "The assigned agent could not complete its role."
                state.update(phase="blocked")
                state.pop("active", None)
                state.pop("armed", None)
                store.save(state)
                return {"systemMessage": "GSD paused. " + state["blocker"]}
            if kind == "UserPromptSubmit":
                return host.context(event, {"blocked": str(exc), "phase": state.get("phase")})
            return {"systemMessage": "GSD paused. " + str(exc)}
    return {}
