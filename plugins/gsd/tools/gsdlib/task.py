"""One isolated agreement and at most four correction rounds in each revision."""

import base64
import json
from pathlib import Path
import re
import secrets
import tempfile
import unicodedata

from . import documents
from .files import PLUGIN, Blocked, check_path, deliver, finish_staging, inventory, key, need, read, text
from .storage import Snapshots, put

ANSWER = "answer.txt"
ROLES = {"implementation": "build-v1", "review": "review-v1"}


def names(values):
    need(isinstance(values, list), "List the exact files.")
    result = [str(check_path(v)) for v in values]
    need(len(result) == len(set(result)), "Repeated path.")
    need(all(p.strip() == p and "`" not in p and
             not any(unicodedata.category(c).startswith("C") for c in p) for p in result),
         "Each path must have an unambiguous visible name.")
    return result


def scope(inputs, outputs):
    """Derive the visible file permissions from the actual lists, never from prose."""
    groups = (("Read", [p for p in inputs if p not in outputs]),
              ("Replace", [p for p in outputs if p in inputs]),
              ("Create", [p for p in outputs if p not in inputs]))
    rows = [label + " " + ", ".join(f"`{p}`" for p in paths) for label, paths in groups if paths]
    return " · ".join(rows)


def visible_value(value):
    quoted = json.dumps(value, ensure_ascii=False).replace("`", r"\u0060")
    return "`" + "".join(c if c.isprintable() else ascii(c)[1:-1] for c in quoted) + "`"


def paired_exports(inputs, outputs, sources):
    """Bind corresponding Word and PDF outputs even if a worker supplied a raw PDF."""
    pairs = {}
    words = [p for p in (outputs or inputs) if p.lower().endswith(".docx")]
    if not words:
        words = [p for p in inputs if p.lower().endswith(".docx")]
    for path in outputs:
        if not path.lower().endswith(".pdf"):
            continue
        matching = [p for p in words if Path(p).with_suffix("") == Path(path).with_suffix("")]
        source = sources.get(path)
        if not source and len(matching or words) == 1:
            source = (matching or words)[0]
        if source and source.lower().endswith(".docx"):
            pairs[path] = source
    return pairs


def agreement(req, store):
    need(set(req) - {"replacements", "chat_source", "summary", "sources", "targets"} ==
         {"offer", "goal", "inputs", "outputs", "preserve", "checks"},
         "Use the agreement and exact check fields from the coordinator reference.")
    need(all(text(req[k]) for k in ("offer", "goal", "preserve")), "Incomplete agreement.")
    inputs, outputs = names(req["inputs"]), names(req["outputs"])
    checks = req["checks"]
    need(isinstance(checks, dict) and checks and all(
        re.fullmatch(r"[A-Za-z0-9._-]{1,48}", k) and text(v) for k, v in checks.items()),
        "Each requirement needs its own stable ID and observable check.")
    all_paths = sorted(set(inputs + outputs))
    need(outputs or ANSWER not in inputs, f"Chat answers reserve {ANSWER}.")
    allowed = set(outputs or [ANSWER])
    sources = req.get("sources", {})
    need(isinstance(sources, dict) and set(sources) <= set(outputs) and
         all(src in all_paths and src != path for path, src in sources.items()),
         "Each derived output needs its own agreed source.")
    targets = req.get("targets", {})
    need(isinstance(targets, dict) and set(targets) <= set(checks) and all(
        names(paths) and set(paths) <= allowed for paths in targets.values()),
        "Check targets must refer to the approved outputs.")
    if "chat_source" in req:
        need(not outputs and text(req["chat_source"]), "A chat source must be the exact original paragraph.")
    if "summary" in req:
        need(not outputs and req["summary"] in checks, "Give the requested one-line summary a check ID.")
    exact = req.get("replacements", {})
    need(isinstance(exact, dict) and set(exact) <= allowed, "Exact replacements must name an output.")
    for path, pairs in exact.items():
        need((not outputs and "chat_source" in req) or sources.get(path, path) in inputs,
             f"Supply the exact source for {path}.")
        need(isinstance(pairs, dict) and pairs and set(pairs) <= set(checks),
             f"Link each literal replacement in {path} to an agreed check ID.")
        need(req.get("summary") not in pairs, "The summary must be checked separately.")
        replacements(list(pairs.values()))
    row = scope(inputs, outputs)
    body = req["offer"].removeprefix(row + "\n\n") if row else req["offer"]
    lines = [row] if row else []
    for path, pairs in exact.items():
        label = f"`{path}` " if outputs else ""
        lines.append(label + " · ".join(
            f"{visible_value(old)} → {visible_value(new)}" for old, new in pairs.values()))
    req["offer"] = "\n\n".join([*lines, body])
    versions = {}
    for p in all_paths:
        target = store.project / p
        need(not any(target == root or root in target.parents for root in (store.home, PLUGIN)),
             "A task cannot target GSD internals.")
        need(Path(p).name.casefold() not in ("agents.md", "claude.md", "agents.override.md") or p not in outputs,
             "Use the separate boot-file setup for communication standards.")
        need(not any(q.startswith(p + "/") for q in all_paths), "File and directory paths overlap.")
        _, meta = read(store.project, p)
        versions[p] = meta
        need(p not in inputs or meta, f"Missing input {p}.")
        need(not meta or p in inputs, f"Include the existing destination {p} in inputs and disclose replacement.")
    md = [f"# {req['goal']}", "", req["offer"], "",
          "## Inputs", *("- " + name for name in inputs),
          "## Outputs", *("- " + name for name in (outputs or ["Chat"])),
          "## Preserve", req["preserve"], "## Checks",
          *(f"- [{k}] {v}" for k, v in checks.items())]
    if exact:
        md.extend(["## Exact replacements, preserve everything else", json.dumps(exact, ensure_ascii=False)])
    if "chat_source" in req:
        md.extend(["## Original chat text", req["chat_source"]])
    if "summary" in req:
        md.extend([f"## Last line [{req['summary']}]", "One separate line summarizing the agreed changes."])
    exports = paired_exports(inputs, outputs, sources)
    if sources or exports:
        md.extend(["## Outputs and their sources", json.dumps({**sources, **exports}, ensure_ascii=False)])
    if targets:
        md.extend(["## Required files by check ID", json.dumps(targets, ensure_ascii=False)])
    return {**req, "exports": exports, "markdown": "\n".join(md) + "\n", "versions": versions}


def confirm(store, state, event_id, verify, capability, reply):
    draft = state["draft"]
    need(draft["shown"] and draft["event"] != event_id, "The current offer was not shown in an earlier turn.")
    need(capability == draft["capability"], "Host permissions or boot context changed. Refresh the offer.")
    need(verify("Did you send this reply in the main chat as the go-ahead for this exact work?\n\n" +
                json.dumps(reply, ensure_ascii=False) + "\n\n" + str(store.project) +
                "\n\n" + draft["agreement"]["offer"]),
         "The sender could not be confirmed. No work started.")
    for path, version in draft["agreement"]["versions"].items():
        need(read(store.project, path)[1] == version, f"{path} changed since the offer. Update the scope first.")
    if "task" not in state:
        state.update(store.start())
    state.pop("draft")
    for k in ("active", "armed", "preview", "blocker", "verdict"):
        state.pop(k, None)
    state["revisions"].append({"agreement": draft["agreement"]})
    state.update(phase="freezing", attempt=0, confirmed=event_id, capability=capability)
    store.save(state)
    freeze_agreement(store, state)


def freeze_agreement(store, state):
    """Continue the same confirmed revision after a failed or interrupted initial freeze."""
    need(state.get("phase") == "freezing" and state.get("confirmed"),
         "No confirmed snapshot is awaiting recovery.")
    snapshots = Snapshots(store, state)
    revision = snapshots.current()
    if not revision.get("sealed"):
        current = inventory(snapshots.root)
        need(snapshots.root.stat().st_ino == state["directory"] and
             all(current.get(p) == info for p, info in state["manifest"].items()),
             "Interrupted snapshot files were preserved. Cancel to retain them separately before starting again.")
        snapshots.create(revision["agreement"])
    snapshots.verify()
    state["phase"] = "implementation"
    state.pop("blocker", None)
    store.save(state)


def propose(store, state, req, event_id, revision, capability):
    need(state.get("phase") not in {"saving", "cleanup", "freezing"}, "Finish recovery first.")
    need(revision == ("task" in state), "Use revise for an existing agreement or propose for a new task.")
    if revision:
        need(state.get("phase") in {"paused", "blocked", "exhausted", "offer"},
             "A revision requires a user scope change or a new decision.")
    draft = agreement(req, store)
    if capability.get("host_context"):
        draft["offer"] = capability["host_context"] + "\n\n" + draft["offer"]
    state.update(phase="offer", draft={"agreement": draft, "event": event_id, "shown": False,
                                       "capability": capability})
    state.setdefault("turns", []).append(event_id)
    for k in ("preview", "held_reply", "active", "armed"):
        state.pop(k, None)
    store.save(state)
    return {"show_verbatim": draft["offer"], "spec": draft["markdown"]}


def outputs(rev):
    return rev["agreement"]["outputs"] or [ANSWER]


def describe(snap, folder, paths):
    result = {}
    for p in paths:
        data, info = read(folder, p)
        if data is None:
            continue
        item = {"path": str(folder / p), "sha256": info["digest"], "mode": oct(info["mode"])}
        if p.lower().endswith(".docx"):
            item["word"] = documents.word(data)[2]
        elif b"\x00" not in data and (len(data) <= 8192 or snap.state["capability"].get("agent_type")):
            # The protected Codex role has no shell. Supply ordinary text directly.
            try:
                item["text"] = data.decode()
            except UnicodeDecodeError:
                pass
        result[p] = item
    return result


def packet(snap, role, agent):
    state, rev = snap.state, snap.current()
    need(state["phase"] == role and role in ROLES, "No assignment for that role.")
    need(text(agent) and agent not in state["agents"], "A new independent agent ID is required.")
    need("active" not in state, "One assignment is already active.")
    assignment = secrets.token_hex(12)
    packet = {"assignment": assignment, "task": state["task"], "role": role, "agent": agent,
              "revision": snap.revision, "spec": snap.spec.read_text(),
              "baseline": describe(snap, snap.base, rev["baseline"]), "allowed": outputs(rev)}
    if rev["candidates"]:
        candidate = rev["candidates"][-1]
        packet.update(candidate=candidate["id"], diff=candidate["diff"],
                      files=describe(snap, snap.candidate(), candidate["files"]))
        if role == "implementation":
            packet["findings"] = candidate["findings"]
        else:
            packet["proofs"] = candidate.get("proofs", {})
    state["active"] = agent
    state["agents"][agent] = {"role": role, "assignment": assignment, "revision": snap.revision}
    return packet


def replacements(pairs):
    need(isinstance(pairs, list) and pairs and all(
        isinstance(p, list) and len(p) == 2 and text(p[0]) and isinstance(p[1], str)
        for p in pairs), "Provide literal old and new pairs.")
    return pairs


def edit(data, change, path):
    need(isinstance(change, dict) and len(change) == 1, "Specify one edit per file.")
    if "text" in change and isinstance(change["text"], str):
        return change["text"].encode()
    if "base64" in change:
        return base64.b64decode(change["base64"], validate=True)
    need(data is not None and "replace" in change, f"Unsupported edit to {path}.")
    pairs = replacements(change["replace"])
    if path.lower().endswith(".docx"):
        return documents.replace_word(data, pairs)
    encoded = [(old.encode(), new.encode()) for old, new in pairs]
    return documents.splice(data, documents.literal_spans(data, encoded, path))


def edit_source(snap, path):
    """Apply a repair to the frozen candidate, or start with the agreed source copy."""
    rev = snap.current()
    if rev["candidates"] and path in rev["candidates"][-1]["files"]:
        return (snap.candidate() / path).read_bytes()
    agreement = rev["agreement"]
    if not agreement["outputs"] and path == ANSWER and "chat_source" in agreement:
        return agreement["chat_source"].encode()
    source = agreement.get("sources", {}).get(path, path)
    if source in rev["baseline"]:
        return (snap.base / source).read_bytes()
    return None


def implementation(snap, report):
    rev = snap.current()
    need(set(report) == {"assignment", "boot", "edits", "changes", "checks", "gaps"} and
         text(report["changes"]) and text(report["checks"]) and isinstance(report["gaps"], list),
         "Implementation needs exact edits, changes, checks and gaps.")
    edits = report["edits"]
    need(isinstance(edits, dict) and set(edits) <= set(outputs(rev)), "An edit exceeds the approved scope.")
    if report["gaps"]:
        raise Blocked("Implementation gaps: " + json.dumps(report["gaps"], ensure_ascii=False))
    files = {}
    with tempfile.TemporaryDirectory(dir=snap.root) as scratch:
        for path, change in edits.items():
            if isinstance(change, dict) and "pdf_from" in change:
                continue
            files[path] = edit(edit_source(snap, path), change, path)
        for path in edits.keys() - files.keys():
            source = edits[path]["pdf_from"]
            need(set(edits[path]) == {"pdf_from"} and source in set(outputs(rev)) | set(rev["baseline"]) and
                 source == rev["agreement"]["exports"].get(path, source) and
                 source.lower().endswith(".docx") and path.lower().endswith(".pdf"),
                 "PDF export requires an agreed Word source and PDF destination.")
            content = files[source] if source in files else edit_source(snap, source)
            need(content is not None, f"The agreed Word source {source} has not been produced.")
            word = Path(scratch) / "working.docx"
            word.write_bytes(content)
            files[path] = documents.pdf(word)
    for path, data in files.items():
        meta = rev["originals"].get(path)
        put(snap.work, path, data, meta["mode"] if meta else 0o600)
    c = snap.freeze()
    snap.capture()
    c["implementation"] = {k: report[k] for k in ("changes", "checks", "gaps")}
    proof_dir = snap.folder / f"proofs-{len(rev['candidates'])}"
    c["proofs"] = {}
    created = []
    for label, root, paths in (("original", snap.base, rev["baseline"]),
                               ("candidate", snap.candidate(), c["files"])):
        for p in paths:
            if p.lower().endswith((".pdf", ".docx")):
                folder = proof_dir / label / p
                proof = documents.proofs(root / p, folder)
                c["proofs"][label + "/" + p] = proof
                created += [Path(page) for page in proof["pages"]]
                created += [folder / leaf for leaf in ("text.txt", "fonts.txt", "render.pdf")]
    snap.capture(created)
    snap.state["phase"] = "review"


def observable_findings(snap, candidate):
    """Test the parts of a verdict that can be checked directly against frozen bytes."""
    rev = snap.current()
    expected = set(outputs(rev))
    missing = expected - candidate["files"].keys()
    extra = set(candidate["diff"]) - expected
    unchanged = expected - missing - candidate["diff"].keys()
    findings = [f"Missing file {p}" for p in sorted(missing)]
    findings += [f"Unauthorized file {p}" for p in sorted(extra)]
    findings += [f"No requested change in {p}" for p in sorted(unchanged)]
    agreement = rev["agreement"]
    if "summary" in agreement and ANSWER not in missing:
        body, _, summary = (snap.candidate() / ANSWER).read_text().rstrip("\r\n").rpartition("\n")
        if not text(body) or not text(summary):
            findings.append(f"Missing separate one-line summary [{agreement['summary']}]")
    for path, changes in agreement.get("replacements", {}).items():
        if path in missing or path in unchanged:
            continue
        original = (agreement["chat_source"].encode() if not agreement["outputs"] else
                    (snap.base / agreement.get("sources", {}).get(path, path)).read_bytes())
        observed = (snap.candidate() / path).read_bytes()
        if "summary" in agreement:
            observed = observed.rstrip(b"\r\n").rpartition(b"\n")[0].rstrip(b"\r\n")
        required = edit(original, {"replace": list(changes.values())}, path)
        if path.lower().endswith(".docx"):
            word, target = documents.word(observed)[2], documents.word(required)[2]
            if any(word[k] != target[k] for k in ("structure", "other_parts")):
                findings.append(f"Unapproved structure or formatting change in {path}")
            observed, required = word["text"].encode(), target["text"].encode()
        if observed != required:
            findings.append(f"{path} differs from the agreed literal edits {', '.join(changes)}")
    for pdf, source in agreement["exports"].items():
        if source in missing or pdf in missing:
            continue
        word = candidate["proofs"]["candidate/" + source]
        rendered = candidate["proofs"]["candidate/" + pdf]
        need(all(p.get("pages") and "pdftotext" in p for p in (word, rendered)),
             f"Cannot compare the rendered {source} and {pdf}.")
        if word["pdftotext"] != rendered["pdftotext"]:
            findings.append(f"{pdf} does not contain the same rendered text as {source}.")
        elif (len(word["pages"]) != len(rendered["pages"]) or any(
                Path(a).read_bytes() != Path(b).read_bytes()
                for a, b in zip(word["pages"], rendered["pages"]))):
            findings.append(f"The rendered pages of {pdf} differ from {source}.")
    return findings


def words(value):
    return set(re.findall(r"[^\W_]+", value.casefold()))


def verify_observations(snap, candidate, checks):
    """Every passing check must point to an actual observation in the reviewed output."""
    allowed = set(outputs(snap.current()))
    covered, evidence = set(), set()
    agreement = snap.current()["agreement"]
    for check in checks:
        if check["status"] != "pass":
            continue
        quotes = check.get("observed")
        check_id = check["id"]
        required = set(agreement.get("targets", {}).get(check_id, allowed))
        literals = {p: pairs[check_id][1] for p, pairs in agreement.get("replacements", {}).items()
                    if check_id in pairs}
        literals.update({pdf: literals[source] for pdf, source in agreement["exports"].items() if source in literals})
        required.update(literals)
        need(isinstance(quotes, dict) and required <= set(quotes) <= allowed,
             f"Check {check['id']} needs observed candidate content.")
        note = check["evidence"]
        observation = " ".join(note.casefold().split())
        need(observation not in evidence, f"Check {check_id} repeats another check's evidence.")
        evidence.add(observation)
        for path, quote in quotes.items():
            need(text(quote), f"Missing observation for {path}.")
            data = (snap.candidate() / path).read_bytes()
            proof = candidate["proofs"].get("candidate/" + path, {})
            if path.lower().endswith(".docx"):
                valid = quote in documents.word(data)[2]["text"]
            elif "pdftotext" in proof:
                valid = quote in proof["pdftotext"]
            else:
                try:
                    content = data.decode()
                    if "summary" in agreement:
                        body, _, summary = content.rstrip("\r\n").rpartition("\n")
                        content = summary if check_id == agreement["summary"] else body
                    valid = quote in content
                except UnicodeDecodeError:
                    valid = quote == candidate["files"][path][0]
            if path in literals and literals[path]:
                need(literals[path] in quote, f"Check {check_id} must show the exact new value in {path}.")
            need(valid, f"Observation for {check['id']} does not match the reviewed {path}.")
            need(words(quote) & words(note) or quote in note,
                 f"Explain the quoted evidence for {check_id} in {path}.")
            covered.add(path)
    need(covered == allowed, "Every deliverable needs candidate-specific observations.")


def review(snap, report):
    rev, state = snap.current(), snap.state
    c = rev["candidates"][-1]
    need(set(report) == {"assignment", "boot", "revision", "candidate", "verdict", "checks",
                         "diff", "unexpected", "unchecked"}, "Incomplete or unexpected review fields.")
    need(type(report["revision"]) is int and report["revision"] == snap.revision and
         report["candidate"] == c["id"], "Review points at another snapshot.")
    expected = set(rev["agreement"]["checks"])
    checks = report["checks"]
    need(isinstance(checks, list) and len(checks) == len(expected) and all(
        isinstance(item, dict) and set(item) - {"observed"} == {"id", "status", "evidence"} and
        item["status"] in {"pass", "fail", "blocked"} and text(item["evidence"]) and
        item["evidence"].strip().casefold().rstrip(".") not in {
            "pass", "ok", "done", "passed", "verified", "unknown", "skipped", "n/a", "looks good"} and
        (item["status"] != "pass" or not re.search(
            r"\b(?:unverified|unchecked|skipped|unknown|(?:not|\w+n['’]t|cannot|never)\s+(?:been\s+)?"
            r"(?:check|verif|inspect|test|view|observ))", item["evidence"], re.I))
        for item in checks) and {item["id"] for item in checks} == expected,
        "Expected exactly one result with concrete evidence per requirement.")
    need(isinstance(report["diff"], dict) and set(report["diff"]) == set(c["diff"])
         and all(text(v) for v in report["diff"].values()), "Explain every file difference.")
    for field in ("unexpected", "unchecked"):
        need(isinstance(report[field], list) and all(text(v) for v in report[field]),
             f"Invalid {field} list.")
    statuses = {item["status"] for item in checks}
    verdict = report["verdict"]
    need(verdict in {"pass", "fail", "blocked"}, "Unknown review verdict.")
    c["review"] = report
    if verdict == "blocked" or "blocked" in statuses or report["unchecked"]:
        raise Blocked("Unverified requirements. " + json.dumps(report["unchecked"] or checks, ensure_ascii=False))
    findings = [item for item in checks if item["status"] == "fail"]
    findings += report["unexpected"] + observable_findings(snap, c)
    if verdict == "pass" and not findings and statuses == {"pass"}:
        verify_observations(snap, c, checks)
        state.update(phase="ready", verdict="pass")
        return
    need(findings, "A failed verdict needs specific findings.")
    c["findings"] = findings
    state["verdict"] = "fail"
    if state["attempt"] == 4:
        state["phase"] = "exhausted"
    else:
        state["attempt"] += 1
        state["phase"] = "implementation"


def report_result(snap, agent, report):
    state = snap.state
    need(agent == state.get("active") and agent in state["agents"], "Unassigned reporting agent.")
    active = state["agents"][agent]
    need(active["role"] == state["phase"] and active["revision"] == snap.revision and
         report.get("assignment") == active["assignment"], "Assignment or role mismatch.")
    need(report.get("boot") == ROLES[state["phase"]], "Required role skill was missing or incorrect.")
    state.pop("active")
    if "blocked" in report:
        raise Blocked(str(report["blocked"]) or "The assigned agent reported a blocker.")
    if state["phase"] == "implementation":
        implementation(snap, report)
    else:
        review(snap, report)


def preview(snap):
    rev, state = snap.current(), snap.state
    c = rev["candidates"][-1]
    need(state["phase"] in {"ready", "preview", "saving"} and state["verdict"] == "pass" and
         c["review"]["verdict"] == "pass" and c["review"]["candidate"] == c["id"],
         "No current passing review.")
    if not rev["agreement"]["outputs"]:
        data = (snap.candidate() / ANSWER).read_bytes().decode()
        need(text(data), "Chat result is empty.")
        return {"chat": data}
    return {"files": [{"preview": str(snap.candidate() / name),
                       "destination": str(snap.store.project / name),
                       "replace": bool(rev["originals"][name])} for name in outputs(rev)]}


def show(snap, message, event_id):
    data = preview(snap)
    need("approve" in message and (data["chat"] in message if "chat" in data else all(
        item["preview"] in message and item["destination"] in message for item in data["files"])),
        "Show every preview and destination or the full reviewed text, then ask for approve.")
    snap.state.update(phase="preview", preview={"binding": binding(snap), "event": event_id})


def binding(snap):
    rev = snap.current()
    return key([snap.store.host, snap.store.session, snap.state["task"], snap.revision, rev["spec"],
                rev["candidates"][-1]["id"], rev["agreement"]["outputs"], str(snap.store.project)])


def finish(store, state):
    """Continue an already authorized delivery or cleanup, including across restarts."""
    snap = Snapshots(store, state)
    rev = snap.current()
    need(state.get("accepted") == binding(snap), "The current version was never accepted.")
    if state["phase"] == "saving":
        snap.verify()
        preview(snap)
        root = store.project
        for p in rev["agreement"]["outputs"]:
            current = read(root, p)[1]
            staged = state["journal"].get(p, {})
            if current != rev["originals"][p] and ("new" not in staged or current != staged["new"]):
                reason = f"{p} changed since the agreement. No newer edits will be overwritten."
                pause_delivery(store, state, reason)
                raise Blocked(reason)
        for p in rev["agreement"]["outputs"]:
            data = (snap.candidate() / p).read_bytes()
            try:
                deliver(root, p, data, rev["originals"][p], state["journal"].setdefault(p, {}),
                        lambda: store.save(state))
            except Blocked as exc:
                pause_delivery(store, state, str(exc))
                raise
        for p in rev["agreement"]["outputs"]:
            need(read(root, p)[1] == state["journal"][p]["new"], f"Could not verify {p}.")
        snap.verify()
        state["phase"] = "cleanup"
        store.save(state)
    need(state["phase"] == "cleanup", "No authorized recovery outstanding.")
    saved = rev["agreement"]["outputs"] or ["reviewed answer in chat"]
    for previous in state["revisions"]:
        for path, entry in previous.get("interrupted_delivery", {}).items():
            finish_staging(store.project, path, entry, previous["originals"][path])
    snap.cleanup()
    state.clear()
    store.save(state)
    return {"saved": saved, "cleanup": "complete"}


def pause_delivery(store, state, reason):
    """Retain the journal and stale staging files for reconciliation. Never replay approval."""
    state["revisions"][-1]["interrupted_delivery"] = state.pop("journal")
    state.pop("accepted", None)
    state.pop("preview", None)
    state.update(phase="paused", blocker=reason)
    store.save(state)
