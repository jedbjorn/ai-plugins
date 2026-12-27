"""Offline conformance tests for GSD. All installation and user files are temporary."""

import json
import base64
import os
from pathlib import Path
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from legacy_gsd import FIXTURE, prepare

ROOT = Path(__file__).resolve().parents[1]
PLUGIN = ROOT / "plugins/gsd"

sys.path.insert(0, str(FIXTURE / "tools"))
from gsdlib import addendum, controller, documents, files, host, storage, task
sys.path.pop(0)


def setUpModule():
    # Exercise the actual protected package, including its active roles and hook paths.
    temp = unittest.enterModuleContext(tempfile.TemporaryDirectory())
    package = prepare(Path(temp) / "protected marketplace")
    unittest.enterModuleContext(patch.multiple(host, PLUGIN=package, BRIDGE=package / "tools/gsd.py"))


def proposal(outputs=None):
    outputs = ["memo.txt"] if outputs is None else outputs
    inputs = ["memo.txt"] if outputs else []
    scope = task.scope(inputs, outputs)
    return {"action": "propose", "offer": (scope + "\n\n" if scope else "") + "Check the change to Friday?",
            "goal": "Replace Tuesday with Friday", "inputs": inputs,
            "outputs": outputs, "preserve": "Retain the meeting time and every other word.",
            "checks": {"date": "Friday only.", "unchanged": "Other words match."}}


class Fixture:
    def __init__(self, base, git=False, host_name="claude", confirm=lambda msg: True):
        self.base, self.host, self.turn = base, host_name, 0
        self.project = base / "work with spaces"
        self.project.mkdir()
        self.memo = self.project / "memo.txt"
        self.memo.write_text("Tuesday at 10.")
        self.memo.chmod(0o640)
        self.store = storage.Store(base / "installation", host_name, "test-chat", self.project)
        self.confirm = confirm
        self.command(action="setup", git=git)

    def event(self, kind, **kwargs):
        event = {"session_id": self.store.session, "hook_event_name": kind,
                 "prompt_id": str(self.turn), "turn_id": str(self.turn), "cwd": str(self.project), **kwargs}
        if self.host == "codex":
            child = kwargs.get("agent_id")
            path = self.base / "transcript"
            profile = {"type": "managed", "file_system": {"type": "restricted", "entries": [{"access": "read"}]},
                       "network": "restricted"}
            context = {"turn_id": str(self.turn), "approval_policy": "never",
                       "sandbox_policy": {"type": "read-only"}, "permission_profile": profile}
            path.write_text(json.dumps({"type": "session_meta", "payload": {
                "id": child or self.store.session, "agent_role": kwargs.get("agent_type"),
                "parent_thread_id": self.store.session if child else None}}) +
                "\n" + json.dumps({"type": "turn_context", "payload": context}) + "\n")
            event["transcript_path"] = str(path)
        result = controller.handle(self.store, event, self.confirm)
        detail = result.get("hookSpecificOutput", {})
        answer = detail.get("additionalContext", "")
        if answer.startswith("GSD host receipt "):
            return json.loads(answer.removeprefix("GSD host receipt "))
        return detail if detail else result

    def command(self, **req):
        cmd = f"python3 -IB '{host.BRIDGE}' <<'GSD'\n{json.dumps(req)}\nGSD"
        return self.event("PreToolUse", tool_name="Bash", tool_input={"command": cmd})

    def submit(self, message, **kwargs):
        self.turn += 1
        return self.event("UserPromptSubmit", prompt=message, **kwargs)

    def stop(self, message):
        return self.event("Stop", last_assistant_message=message)

    def begin(self, req=None):
        req = req or proposal()
        detail = self.command(**req)
        assert "show_verbatim" in detail, detail
        self.stop(detail["show_verbatim"])
        answer = self.submit("Yes.")
        assert "spawn_with" in answer, answer
        return answer

    def launch(self, agent):
        frame = self.command(action="status")
        assert "spawn_with" in frame, frame
        marker, role = frame["spawn_with"], frame["phase"]
        if self.host == "claude":
            name = "gsd:" + role
            tool = {"tool_name": "Agent", "tool_input": {"subagent_type": name, "prompt": marker,
                                                          "run_in_background": False}}
        else:
            name = frame.get("agent_type", "default")
            tool = {"tool_name": "spawn_agent", "tool_input": {"fork_context": False, "message": marker}}
            if "agent_type" in frame:
                tool["tool_input"]["agent_type"] = name
        result = self.event("PreToolUse", **tool)
        assert result == {}, result
        launch = self.event("SubagentStart", agent_id=agent, agent_type=name)
        if self.host == "codex":
            assert task.ROLES[role] in launch["additionalContext"], launch
            launch = self.event("UserPromptSubmit", agent_id=agent, agent_type=name, prompt=marker)
        data = launch["task_data"]
        if "packet_file" in data:
            data = json.loads(Path(data["packet_file"]).read_text())
        self.packet = data
        self.current_agent = agent
        self.role_type = name
        return data

    def report(self, **body):
        return self.event("SubagentStop", agent_id=self.current_agent, agent_type=self.role_type,
                          last_assistant_message=json.dumps({"assignment": self.packet["assignment"],
                          "boot": task.ROLES[self.packet["role"]], **body}))

    def build(self, agent="builder", edits=None):
        packet = self.launch(agent)
        result = self.report(edits=edits if edits is not None else {"memo.txt": {"replace": [["Tuesday", "Friday"]]}},
                             changes="Day adjusted", checks="Read back new text.", gaps=[])
        assert not result, result
        return packet

    def review(self, agent="checker", **overrides):
        p = self.launch(agent)
        quotes = {k: v["text"] for k, v in p["files"].items() if "text" in v and k in p["allowed"]}
        fields = {"verdict": "pass", "revision": p["revision"], "candidate": p["candidate"],
                  "checks": [{"id": name, "status": "pass", "evidence": ev, "observed": quotes}
                             for name, ev in (("date", "Only Friday remains."), ("unchanged", "Still at 10."))],
                  "unexpected": [], "unchecked": [], "diff": {k: "Only the day changed." for k in p["diff"]}}
        return self.report(**{**fields, **overrides})

    def present(self):
        result = self.command(action="status")
        assert "show" in result, result
        show = result["show"]
        body = show.get("chat") or "\n".join(f"{e['preview']} -> {e['destination']}" for e in show["files"])
        assert self.stop(body + "\nReply approve") == {}
        return show


class Workflow(unittest.TestCase):
    def make(self, *args, **kwargs):
        workspace = tempfile.TemporaryDirectory(prefix="gsd test ")
        self.addCleanup(workspace.cleanup)
        env = patch.dict(os.environ, {"HOME": workspace.name, "CODEX_HOME": workspace.name + "/.codex",
                                      "CLAUDE_CONFIG_DIR": workspace.name + "/.claude"})
        env.start()
        self.addCleanup(env.stop)
        return Fixture(Path(workspace.name), *args, **kwargs)

    def test_delivery_both_hosts_and_modes(self):
        for name in ("codex", "claude"):
            for git in ([False, True] if shutil.which("git") else [False]):
                with self.subTest(host=name, git=git):
                    h = self.make(git=git, host_name=name)
                    h.begin()
                    original = h.memo.read_bytes()
                    state = h.store.load()
                    self.assertEqual(state["mode"], "git" if git else "copy")
                    root = h.store.home / state["task"]
                    if git:
                        self.assertTrue((root / "1/work/.git").is_file())
                    b = h.build()
                    self.assertFalse(h.review())
                    r = h.packet
                    self.assertEqual(b["spec"], r["spec"])
                    self.assertNotEqual(b["assignment"], r["assignment"])
                    self.assertNotIn("changes", r)
                    self.assertEqual(h.memo.read_bytes(), original)
                    show = h.present()
                    self.assertEqual(Path(show["files"][0]["preview"]).read_text(), "Friday at 10.")
                    self.assertEqual(h.submit("  approve \n")["cleanup"], "complete")
                    self.assertEqual(h.memo.read_text(), "Friday at 10.")
                    self.assertEqual(stat.S_IMODE(h.memo.stat().st_mode), 0o640)
                    self.assertFalse(root.exists())
                    self.assertFalse(h.store.record.exists())
                    self.assertFalse((h.project / ".git").exists())
                    self.assertEqual(set(h.project.iterdir()), {h.memo})

    def test_setup_one_time_and_ordinary_request_cost(self):
        h = self.make()
        original = set(h.project.iterdir())
        for project in (h.project, h.base):
            h.store = storage.Store(h.store.home, "claude", "another-session", project)
            with patch("subprocess.run", side_effect=AssertionError("unexpected command")), \
                 patch("os.walk", side_effect=AssertionError("unexpected project scan")):
                for question in ("Correct this typo", "Do five things"):
                    result = h.submit(question)
                    self.assertIn(">4 steps", result["additionalContext"])
                    self.assertNotIn("setup is available", str(result))
                self.assertEqual(h.submit("Do five things", agent_id="child"), {})
                self.assertEqual(h.submit("approve", source="schedule"), {})
        self.assertEqual(set(h.project.iterdir()), original)
        self.assertEqual(list(h.store.home.iterdir()), [h.store.prefs])
        self.assertNotIn("Correct this typo", h.store.prefs.read_text())

    def test_offer_ignored_or_declined(self):
        h = self.make()
        h.command(**proposal())
        self.assertIn("blocked", h.submit("yes"))
        h.stop(proposal()["offer"])
        self.assertTrue(h.submit("no")["declined"])
        self.assertEqual(set(h.store.home.iterdir()), {h.store.prefs})
        self.assertEqual(h.memo.read_text(), "Tuesday at 10.")

    def test_exact_displayed_permissions(self):
        h = self.make()
        (h.project / "different.txt").write_text("Sensitive data")
        req = proposal(["memo.txt", "out.txt"])
        req["offer"] = "Read just-memo.txt and keep out.txt.bak?"
        req["inputs"].append("different.txt")
        result = h.command(**req)
        shown = result["show_verbatim"]
        self.assertIn("Read `different.txt` · Replace `memo.txt` · Create `out.txt`", shown)
        self.assertEqual(h.stop(req["offer"])["decision"], "block")
        self.assertIn("blocked", h.submit("yes"))
        self.assertNotIn("task", h.store.load())
        h.stop(shown)
        self.assertIn("spawn_with", h.submit("Yes, please."))
        self.assertIn("different.txt", h.launch("worker")["baseline"])

    def test_conversational_scope_requires_local_confirmation(self):
        for name in ("claude", "codex"):
            for reply in ("yes", "Yes, please.", "Sure", "Oui."):
                confirmed = []
                h = self.make(host_name=name, confirm=lambda msg: confirmed.append(msg) or False)
                h.stop(h.command(**proposal())["show_verbatim"])
                self.assertEqual(h.submit(reply, source="scheduled"), {})
                self.assertEqual(h.submit(reply, from_agent=True), {})
                self.assertFalse(confirmed)
                self.assertIn("blocked", h.submit(reply))
                self.assertIn("Replace `memo.txt`", confirmed[0])
                self.assertNotIn("task", h.store.load())
                h.confirm = lambda msg: True
                self.assertIn("blocked", h.submit(reply, turn_id="3", prompt_id="3"))
                self.assertIn("spawn_with", h.submit(reply))
            for reply in ("No, thanks", "Just do it normally.", "non merci"):
                h = self.make(host_name=name)
                h.stop(h.command(**proposal())["show_verbatim"])
                self.assertTrue(h.submit(reply)["declined"])
                self.assertFalse(h.stop("No problem."))
                self.assertIn(">4 steps", h.submit("New request")["additionalContext"])

    def test_coordinator_resolves_offer_and_preview_followups_with_one_local_start(self):
        for adapter in ("claude", "codex"):
            for reply in ("Sure, go ahead.", "Yes, do it.", "Tout à fait, vous pouvez y aller.",
                          "Please use the scope we agreed on.",
                          "That covers exactly what I need. Let's get started."):
                with self.subTest(adapter=adapter, reply=reply):
                    prompts = []
                    h = self.make(host_name=adapter, confirm=lambda msg: prompts.append(msg) or True)
                    offer = h.command(**proposal())["show_verbatim"]
                    h.stop(offer)
                    draft = h.store.load()["draft"]
                    for question in ("Are you keeping the same files, formatting and layout?",
                                     "Et pour la mise en page ?", "I’m looking at the original right now."):
                        self.assertEqual(h.submit(question)["held"], "offer")
                        self.assertEqual(h.command(action="inquiry")["phase"], "offer")
                        self.assertFalse(h.stop("The scope is unchanged."))
                        self.assertEqual(h.store.load()["draft"], draft)
                    self.assertEqual(h.submit(reply)["held"], "offer")
                    self.assertNotIn("task", h.store.load())
                    self.assertEqual(h.command(action="start", reply="yes")["permissionDecision"], "deny")
                    self.assertFalse(prompts)
                    self.assertIn("spawn_with", h.command(action="start"))
                    self.assertEqual(len(prompts), 1)
                    self.assertIn(offer, prompts[0])
                    self.assertIn(reply, prompts[0])
                    self.assertNotIn("held_reply", h.store.load())
                    self.assertEqual(h.command(action="start")["permissionDecision"], "deny")
                    h.build()
                    h.review()
                    h.present()
                    preview = h.store.load()["preview"]
                    for question in ("Are the fonts and layout unchanged?", "What changed, exactly?",
                                     "Merci, je vais regarder ça.", "Did you edit the day and keep the time?"):
                        self.assertEqual(h.submit(question)["held"], "preview")
                        self.assertEqual(h.command(action="start")["permissionDecision"], "deny")
                        self.assertEqual(h.command(action="inquiry")["phase"], "preview")
                        self.assertFalse(h.stop("Only the day changed."))
                        self.assertEqual(h.store.load()["preview"], preview)
                        self.assertEqual(h.memo.read_text(), "Tuesday at 10.")
                    self.assertEqual(len(prompts), 1)
                    self.assertEqual(h.submit("approve")["cleanup"], "complete")
                    self.assertEqual(len(prompts), 2)

    def test_held_offer_start_needs_same_real_turn_and_confirmation(self):
        for adapter in ("claude", "codex"):
            for outcome in ("declined prompt", "turn ended", "new turn", "new offer", "cancel", "different turn"):
                with self.subTest(adapter=adapter, outcome=outcome):
                    prompts = []
                    h = self.make(host_name=adapter, confirm=lambda msg: prompts.append(msg) or False)
                    h.stop(h.command(**proposal())["show_verbatim"])
                    reply = "Please go forward with precisely that plan."
                    for fields in ({"source": "scheduled"}, {"agent_id": "worker"}, {"role": "tool"}):
                        self.assertEqual(h.submit(reply, **fields), {})
                        self.assertEqual(h.command(action="start")["permissionDecision"], "deny")
                    self.assertEqual(h.submit(reply)["held"], "offer")
                    if outcome == "turn ended":
                        h.stop("No action.")
                    elif outcome == "new turn":
                        self.assertIn(">4 steps", h.submit("New question")["additionalContext"])
                    elif outcome == "new offer":
                        self.assertIn("show_verbatim", h.command(**proposal([])))
                    elif outcome == "cancel":
                        self.assertTrue(h.command(action="cancel")["declined"])
                    elif outcome == "different turn":
                        h.turn += 1
                    self.assertEqual(h.command(action="start")["permissionDecision"], "deny")
                    self.assertEqual(h.command(action="start")["permissionDecision"], "deny")
                    self.assertEqual(len(prompts), 1 if outcome == "declined prompt" else 0)
                    self.assertNotIn("task", h.store.load())

    def test_held_ambiguous_preview_defaults_to_no_delivery(self):
        for disposition in ("pause", "cancel", "unresolved", "next turn"):
            h = self.make()
            h.begin()
            h.build()
            h.review()
            h.present()
            message = "Alors, on en reste là." if disposition == "cancel" else "Finalement je préfère le samedi."
            self.assertEqual(h.submit(message)["held"], "preview")
            if disposition in {"pause", "cancel"}:
                h.command(action=disposition)
            elif disposition == "unresolved":
                h.stop("Waiting.")
            if disposition != "next turn":
                self.assertEqual(h.command(action="inquiry")["permissionDecision"], "deny")
            self.assertIn("blocked", h.submit("approve"))
            self.assertEqual(h.command(action="inquiry")["permissionDecision"], "deny")
            self.assertEqual(h.memo.read_text(), "Tuesday at 10.")
            if disposition == "cancel":
                self.assertIn(">4 steps", h.submit("A separate ordinary task")["additionalContext"])

    def test_change_during_offer_requires_the_updated_scope(self):
        for adapter in ("claude", "codex"):
            prompts = []
            h = self.make(host_name=adapter, confirm=lambda msg: prompts.append(msg) or True)
            h.stop(h.command(**proposal())["show_verbatim"])
            self.assertEqual(h.submit("Yes, but use Saturday instead.")["held"], "offer")
            revised = dict(proposal(), action="revise", goal="Use Saturday.", offer="Use Saturday?",
                           checks={"date": "Saturday replaces Tuesday."})
            scope = h.command(**revised)["show_verbatim"]
            self.assertIn("Saturday", scope)
            self.assertEqual(h.command(action="start")["permissionDecision"], "deny")
            self.assertFalse(prompts)
            h.stop(scope)
            self.assertEqual(h.submit("That’s exactly right.")["held"], "offer")
            self.assertIn("spawn_with", h.command(action="start"))
            self.assertEqual(len(prompts), 1)
            self.assertIn(scope, prompts[0])
            self.assertNotIn("Friday", prompts[0])
            self.assertEqual(h.store.load()["revisions"][0]["agreement"]["goal"], "Use Saturday.")

    def test_request_for_a_change_revokes_any_preview(self):
        for message, kwargs in [("Could you change Friday to Saturday instead?", {}),
                                ("approve but change Friday", {}), ("approve", {"attachments": ["change"]})]:
            h = self.make()
            h.begin()
            h.build()
            h.review()
            h.present()
            h.submit(message, **kwargs)
            self.assertEqual(h.store.load()["phase"], "paused")
            self.assertIn("blocked", h.submit("approve"))
            self.assertEqual(h.memo.read_text(), "Tuesday at 10.")
        h = self.make()
        h.begin()
        self.assertEqual(h.submit("Please change the date.")["phase"], "paused")
        self.assertNotIn("spawn_with", h.command(action="status"))

    def test_cancellation_retains_independent_work(self):
        for name in ("codex", "claude"):
            h = self.make(host_name=name)
            h.begin()
            h.build()
            h.review()
            pending = Path(h.present()["files"][0]["preview"])
            original = h.store.load()["task"]
            self.assertTrue(h.submit("cancel")["paused"])
            self.assertIn(">4 steps", h.submit("A new task")["additionalContext"])
            self.assertFalse(h.store.record.exists())
            self.assertTrue(list(h.store.home.glob("*." + original + ".canceled.json")))
            h.begin(proposal([]))
            self.assertNotEqual(original, h.store.load()["task"])
            h.build("new builder", {"answer.txt": {"text": "Friday at 10."}})
            h.review("new reviewer")
            h.present()
            self.assertEqual(h.submit("approve")["cleanup"], "complete")
            self.assertEqual(pending.read_text(), "Friday at 10.")
            self.assertEqual(h.memo.read_text(), "Tuesday at 10.")

    def test_drift_between_offer_and_authorization(self):
        h = self.make()
        h.command(**proposal())
        h.stop(proposal()["offer"])
        h.memo.write_text("New source")
        self.assertIn("changed", h.submit("yes")["blocked"])
        self.assertNotIn("task", h.store.load())
        self.assertEqual(h.memo.read_text(), "New source")

    def test_rendered_checks_require_actual_viewer_results(self):
        def proof(source, directory):
            directory.mkdir(parents=True)
            page = directory / "page-1.png"
            page.write_bytes(b"fixture")
            return {"pages": [str(page)]}

        with patch.object(documents, "proofs", proof):
            for seen in [False, True]:
                h = self.make()
                h.begin(proposal(["memo.txt", "copy.pdf"]))
                h.build(edits={"memo.txt": {"text": "Friday at 10."}, "copy.pdf": {"text": "Friday at 10."}})
                packet = h.launch("reader")
                path, = packet["proofs"]["candidate/copy.pdf"]["pages"]
                fields = dict(agent_id="reader", agent_type="gsd:review", tool_name="Read",
                              tool_input={"file_path": path})
                self.assertEqual(h.event("PreToolUse", **fields), {})
                h.event("PostToolUse", tool_response={"type": "image" if seen else "text"}, **fields)
                h.report(verdict="pass", revision=packet["revision"], candidate=packet["candidate"],
                         checks=[{"id": k, "status": "pass", "evidence": ev,
                                  "observed": {"memo.txt": "Friday at 10.", "copy.pdf": "Friday at 10."}}
                                 for k, ev in (("date", "Only Friday remains."), ("unchanged", "Still at 10."))],
                         diff={"memo.txt": "Day changed", "copy.pdf": "PDF saved"}, unexpected=[], unchecked=[])
                self.assertEqual(h.store.load()["phase"], "ready" if seen else "blocked")

    def test_no_git_available(self):
        h = self.make(git=True)
        with patch("shutil.which", return_value=None), patch("subprocess.run", side_effect=AssertionError):
            h.begin()
            h.build()
            h.review()
            h.present()
            self.assertEqual(h.submit("approve")["cleanup"], "complete")

    def test_chat_only(self):
        h = self.make()
        original = set(h.project.iterdir())
        h.begin(proposal([]))
        h.build(edits={"answer.txt": {"text": "Friday at 10."}})
        h.review()
        self.assertIn("block", h.stop("Reply approve")["decision"])
        self.assertIn("blocked", h.submit("approve"))
        self.assertEqual(h.present(), {"chat": "Friday at 10."})
        self.assertEqual(h.submit("approve")["saved"], ["reviewed answer in chat"])
        self.assertEqual(set(h.project.iterdir()), original)
        self.assertEqual(h.memo.read_text(), "Tuesday at 10.")

    def test_exact_chat_changes_and_separate_summary(self):
        source = "Alex meets the team on Monday at 9 in Room A."
        edits = {"day": ["Monday", "Friday"], "time": ["9", "10"],
                 "room": ["Room A", "Room B"], "person": ["Alex", "Sam"]}
        body = "Sam meets the team on Friday at 10 in Room B."
        summary = "Changed the day, time, meeting room and attendee."
        checked = {**{k: pair[1] for k, pair in edits.items()}, "preserve": "meets the team", "summary": summary}
        req = dict(action="propose", offer="Update the four details and give a one-line summary?",
                   goal="Edit the paragraph and summarize.", inputs=[], outputs=[], preserve="Every other word.",
                   checks={**{k: f"{v[0]} to {v[1]}" for k, v in edits.items()},
                           "preserve": "Other words unchanged.", "summary": "Separate one-line summary."},
                   chat_source=source, summary="summary", replacements={"answer.txt": edits})
        for git in ([False, True] if shutil.which("git") else [False]):
            for adapter in ("codex", "claude"):
                with self.subTest(git=git, host=adapter):
                    h = self.make(host_name=adapter, git=git)
                    h.begin(req)
                    for index, result in enumerate((
                            "Alex meets the team on Friday at 10 in Room A. An invented sentence.",
                            body, body + " Unrequested detail.\n" + summary, body + "\n" + summary)):
                        h.build(f"author-{index}", {"answer.txt": {"text": result}})
                        p = h.launch(f"review-{index}")
                        h.report(verdict="pass", revision=p["revision"], candidate=p["candidate"],
                                 checks=[{"id": k, "status": "pass",
                                          "evidence": f"Observed {v}" if index == 3 else "All requirements have been met.",
                                          "observed": {"answer.txt": v if index == 3 else "Alex"}}
                                         for k, v in checked.items()],
                                 unexpected=[], unchecked=[], diff={"answer.txt": "Chat result."})
                        self.assertEqual(h.store.load()["phase"], "ready" if index == 3 else "implementation")
                    self.assertEqual(h.present()["chat"], body + "\n" + summary)
                    self.assertEqual(h.submit("approve")["cleanup"], "complete")
                    self.assertEqual(set(h.project.iterdir()), {h.memo})

    def test_repeated_or_unrelated_evidence_is_never_sufficient(self):
        for note in ("All requirements have been met.", "Alex appears in the answer."):
            h = self.make()
            h.begin(proposal([]))
            h.build(edits={"answer.txt": {"text": "Alex meets the team. An invented sentence."}})
            h.review(checks=[{"id": k, "status": "pass", "evidence": note, "observed": {"answer.txt": "Alex"}}
                             for k in ("date", "unchanged")])
            self.assertEqual(h.store.load()["phase"], "blocked")
            self.assertIn("blocked", h.submit("approve"))

    def test_conversational_questions_and_cancellation(self):
        for adapter in ("claude", "codex"):
            h = self.make(host_name=adapter)
            h.begin()
            h.build()
            h.review()
            preview = Path(h.present()["files"][0]["preview"])
            for question in ("Which other details stayed the same?", "Did you change anything else?",
                             "Can you explain what stayed the same?", "Can I see the original?",
                             "Can I have another look at this?", "Could I take a closer look?",
                             "What changed? Which details are still the same?", "`approve`"):
                self.assertEqual(h.submit(question)["phase"], "preview")
                self.assertFalse(h.stop("Only the day changed."))
            self.assertTrue(h.submit("Please cancel this task.")["paused"])
            self.assertFalse(h.store.record.exists())
            self.assertIn(">4 steps", h.submit("A new request")["additionalContext"])
            self.assertTrue(preview.exists())
            self.assertEqual(h.memo.read_text(), "Tuesday at 10.")

    def test_entire_reply_can_revoke_delivery(self):
        for git in ([False, True] if shutil.which("git") else [False]):
            for adapter in ("claude", "codex"):
                for message in ("Which day is it? Change it to Saturday.", "Do change Friday to Saturday.",
                                "Do you mind moving the meeting to Saturday?",
                                "Is the time correct, or can you make it 11?", "What changed?\nMake it shorter."):
                    with self.subTest(adapter=adapter, git=git, message=message):
                        h = self.make(git=git, host_name=adapter)
                        h.begin()
                        h.build()
                        h.review()
                        h.present()
                        self.assertEqual(h.submit(message)["phase"], "paused")
                        self.assertEqual(h.command(action="inquiry")["permissionDecision"], "deny")
                        self.assertIn("blocked", h.submit("approve"))
                        self.assertEqual(h.memo.read_text(), "Tuesday at 10.")
                        self.assertIn("show_verbatim", h.command(**{**proposal(), "action": "revise"}))

    def test_coordinator_can_invalidate_preview_or_resolve_an_inquiry_only_in_turn(self):
        for action in ("inquiry", "expired", "pause", "revise", "invalid draft"):
            h = self.make()
            h.begin()
            h.build()
            h.review()
            h.present()
            if action in ("inquiry", "expired"):
                receipt = h.submit("Puis-je revoir le résultat ?")
                self.assertIn("inquiry", receipt["action"])
                if action == "inquiry":
                    self.assertEqual(h.command(action="inquiry")["phase"], "preview")
                    h.stop("Voici le résultat.")
                    self.assertEqual(h.submit("approve")["cleanup"], "complete")
                    continue
                h.stop("Checking.")
            else:
                # The coordinator can act on the meaning even when syntax looks informational.
                self.assertEqual(h.submit("Is Saturday a better day?")["phase"], "preview")
                if action == "pause":
                    self.assertEqual(h.command(action=action)["phase"], "paused")
                elif action == "revise":
                    draft = {**proposal(), "action": action, "goal": "Replace Tuesday with Saturday."}
                    self.assertIn("show_verbatim", h.command(**draft))
                else:
                    self.assertEqual(h.command(action="revise")["permissionDecision"], "deny")
            self.assertEqual(h.command(action="inquiry")["permissionDecision"], "deny")
            self.assertIn("blocked", h.submit("approve"))
            self.assertEqual(h.memo.read_text(), "Tuesday at 10.")

    def test_approval_scope_identity_and_replay(self):
        called = []
        h = self.make(confirm=lambda msg: "go-ahead" in msg or called.append(msg) or len(called) == 2)
        h.begin()
        self.assertIn("blocked", h.submit("approve"))
        stale = str(h.turn)
        h.build()
        h.review()
        self.assertIn("blocked", h.submit("approve"))
        h.present()
        for fields in ({"source": "scheduled"}, {"agent_id": "builder"}, {"sender": "child"},
                       {"origin": "assistant"}, {"role": "tool"}):
            self.assertEqual(h.submit("approve", **fields), {})
        self.assertIn("blocked", h.submit("approve", prompt_id=stale))
        for message in ('"approve"', "approved", "looks good", "Approve"):
            h.submit(message)
            self.assertEqual(h.memo.read_text(), "Tuesday at 10.")
            h.present()
        h.submit("What changed?")
        self.assertFalse(called)
        self.assertIn("blocked", h.submit("approve"))
        self.assertEqual(h.memo.read_text(), "Tuesday at 10.")
        other = storage.Store(h.store.home, "claude", "different-chat", h.project)
        real, h.store = h.store, other
        self.assertIn("blocked", h.submit("approve"))
        h.store = real
        self.assertEqual(h.submit("approve")["cleanup"], "complete")
        self.assertEqual(len(called), 2)
        self.assertIn("blocked", h.submit("approve"))
        self.assertEqual(len(called), 2)

    def test_change_and_revision_invalidate_preview(self):
        h = self.make(git=bool(shutil.which("git")))
        h.begin()
        h.build()
        h.review()
        show = h.present()
        old = Path(show["files"][0]["preview"])
        self.assertEqual(h.submit("Could you change Friday to Monday instead?")["phase"], "paused")
        self.assertIn("blocked", h.submit("approve"))
        self.assertTrue(old.exists())
        req = proposal()
        req["action"] = "revise"
        req["offer"] = "Check the Monday version?"
        req["goal"] = "Replace Tuesday with Monday instead"
        req["checks"]["date"] = "Monday only"
        h.begin(req)
        self.assertEqual(h.store.load()["revisions"][0]["agreement"]["goal"], proposal()["goal"])
        self.assertIn("blocked", h.submit("approve"))
        data = h.build("new-builder", {"memo.txt": {"replace": [["Tuesday", "Monday"]]}})
        self.assertEqual(data["revision"], 2)
        self.assertNotIn("files", data)
        h.review("new-reader", checks=[{"id": k, "status": "pass", "evidence": ev,
                                        "observed": {"memo.txt": "Monday at 10."}}
                                      for k, ev in (("date", "Only Monday"), ("unchanged", "Still at 10"))])
        h.present()
        self.assertEqual(h.submit("approve")["cleanup"], "complete")
        self.assertFalse(old.exists())
        self.assertEqual(h.memo.read_text(), "Monday at 10.")

    def test_repair_limit_survives_restart(self):
        for last in (1, 4, 5):
            with self.subTest(failures=last):
                h = self.make(git=bool(shutil.which("git")))
                h.begin()
                for attempt in range(min(last + 1, 5)):
                    h.store = storage.Store(h.store.home, "claude", h.store.session, h.project)
                    changes = {"memo.txt": {"text": "Friday at 10." + (" Extra" if attempt < last else "")}}
                    brief = h.build(f"build-{attempt}", changes)
                    self.assertEqual("findings" in brief, bool(attempt))
                    self.assertEqual(h.store.load()["attempt"], attempt)
                    result = h.review(f"check-{attempt}", **({"verdict": "fail", "unexpected": ["Extra word"]}
                                                             if attempt < last else {}))
                    self.assertFalse(result, result)
                    self.assertNotIn("findings", h.packet)
                    self.assertNotIn("Extra word", str(h.packet))
                current = h.command(action="status")
                if last == 5:
                    self.assertEqual(current, {"phase": "exhausted", "repairs": 4, "findings": ["Extra word"]})
                    self.assertEqual(len(h.store.load()["agents"]), 10)
                    self.assertIn("blocked", h.submit("approve"))
                    self.assertEqual(h.memo.read_text(), "Tuesday at 10.")
                else:
                    self.assertEqual(current["phase"], "ready")
                    h.present()
                    self.assertEqual(h.submit("approve")["cleanup"], "complete")

    def test_block_incomplete_or_unverifiable_results(self):
        for override in [
            {"revision": 99}, {"candidate": "different"}, {"assignment": "other"},
            {"checks": []}, {"checks": [{"id": "date", "status": "pass", "evidence": "unchanged"}] * 2},
            {"checks": [{"id": k, "status": "pass", "evidence": "done"} for k in ("date", "unchanged")]},
            {"unchecked": ["Missing viewer"]}, {"diff": {}}, {"boot": "build-v1"},
        ]:
            with self.subTest(report=override):
                h = self.make()
                h.begin()
                h.build()
                self.assertIn("systemMessage", h.review(**override))
                self.assertEqual(h.store.load()["phase"], "blocked")
                self.assertIn("blocked", h.submit("approve"))

    def test_pass_requires_an_actual_change_and_matching_observations(self):
        h = self.make()
        h.begin()
        h.build(edits={})
        h.review()
        self.assertIn("No requested change in memo.txt", h.launch("repair")["findings"])
        for evidence, observed in [("I did not check this.", "Friday"), ("Only Friday.", "Saturday"),
                                   ("Friday replaces Tuesday.", "")]:
            h = self.make()
            h.begin()
            h.build()
            h.review(checks=[{"id": k, "status": "pass", "evidence": evidence,
                              "observed": {"memo.txt": observed}} for k in ("date", "unchanged")])
            self.assertEqual(h.store.load()["phase"], "blocked")
            self.assertNotIn("show", h.command(action="status"))
        h = self.make()
        req = proposal()
        req["replacements"] = {"memo.txt": {"date": ["Tuesday", "Friday"]}}
        self.assertIn('`"Tuesday"` → `"Friday"`', h.command(**req)["show_verbatim"])
        h.begin(req)
        h.build(edits={"memo.txt": {"text": "Friday at 11."}})
        h.review()
        self.assertIn("differs from the agreed literal edits", str(h.launch("repair")["findings"]))

    def test_faulty_resume_files_fail_even_when_the_reviewer_claims_success(self):
        changes = {"phone": ["555-0101", "555-0102"], "email": ["demo@", "test@"],
                   "start": ["2020", "2019"], "end": ["2023", "2024"]}
        for fault in ("invented line", "font change", "unrelated decision", "2 of 4", "3 of 4", "missing PDF"):
            with self.subTest(fault=fault):
                h = self.make()
                source = Documents.resume()
                (h.project / "resume.docx").write_bytes(source)
                required = ["resume.docx"] + (["resume.pdf"] if fault == "missing PDF" else [])
                req = dict(action="propose", offer="Update the four fields only?", goal="Correct my résumé.",
                           inputs=["resume.docx"], outputs=required, preserve="Keep font, layout and other text.",
                           replacements={"resume.docx": changes}, checks={**{k: f"{v[0]} to {v[1]}"
                               for k, v in changes.items()}, "style": "Original text and font otherwise unchanged."})
                h.begin(req)
                count = int(fault[0]) if "of 4" in fault else 4
                modified = Documents.resume(fault=fault)
                candidate = documents.replace_word(modified, list(changes.values())[:count])
                with patch.object(documents, "proofs", return_value={"pages": []}):
                    h.build(edits={"resume.docx": {"base64": base64.b64encode(candidate).decode()}})
                p = h.launch("reviewer")
                self.assertEqual(p["files"]["resume.docx"]["word"], documents.word(candidate)[2])
                h.report(verdict="pass", revision=p["revision"], candidate=p["candidate"],
                    checks=[{"id": k, "status": "pass", "evidence": "All four fields are present.",
                             "observed": {"resume.docx": "555-0102"}} for k in req["checks"]],
                    unexpected=[], unchecked=[], diff={"resume.docx": "Four replacements."})
                self.assertEqual(h.store.load()["phase"], "implementation")
                expected = {"invented line": "formatting", "font change": "formatting", "missing PDF": "Missing file"}
                self.assertIn(expected.get(fault, "literal edits"), str(h.launch("repair")["findings"]))
                self.assertEqual((h.project / "resume.docx").read_bytes(), source)
        h = self.make()
        h.begin(proposal(["memo.txt", "copy.txt"]))
        h.build()
        h.review()
        self.assertIn("Missing file copy.txt", h.launch("repair")["findings"])

    def test_first_literal_edit_uses_agreed_source_and_repair_uses_candidate(self):
        for git in ([False, True] if shutil.which("git") else [False]):
            for adapter in ("claude", "codex"):
                for name in ("answer.txt", "final.txt"):
                    with self.subTest(adapter=adapter, git=git, name=name):
                        h = self.make(git=git, host_name=adapter)
                        if name == "answer.txt":
                            req = dict(proposal([]), chat_source=h.memo.read_text())
                        else:
                            req = dict(proposal([name]), sources={name: "memo.txt"})
                        req["replacements"] = {name: {"date": ["Tuesday", "Friday"]}}
                        h.begin(req)
                        h.build(edits={name: {"replace": [["Tuesday", "Saturday"]]}})
                        h.review()
                        self.assertEqual(h.store.load()["phase"], "implementation")
                        h.build("repair", {name: {"replace": [["Saturday", "Friday"]]}})
                        h.review("fresh")
                        show = h.present()
                        self.assertEqual(h.submit("approve")["cleanup"], "complete")
                        result = show.get("chat") or (h.project / name).read_text()
                        self.assertEqual(result, "Friday at 10.")
                        self.assertEqual(h.memo.read_text(), "Tuesday at 10.")

    def test_disjoint_edits_are_order_independent_in_chat_and_text_reviews(self):
        source, final = "2020 to 2023.", "2023 to 2024."
        updates = {"start": ["2020", "2023"], "end": ["2023", "2024"]}
        for git in ([False, True] if shutil.which("git") else [False]):
            for adapter in ("claude", "codex"):
                for name in ("answer.txt", "memo.txt"):
                    for literal in (True, False):
                        with self.subTest(adapter=adapter, git=git, name=name, literal=literal):
                            h = self.make(git=git, host_name=adapter)
                            h.memo.write_text(source)
                            req = dict(proposal([] if name == "answer.txt" else [name]),
                                       goal="Update both years.", offer="Update the two dates?",
                                       replacements={name: updates}, preserve="Everything else.",
                                       checks={"start": "Starts in 2023.", "end": "Ends in 2024."})
                            if name == "answer.txt":
                                req["chat_source"] = source
                            h.begin(req)
                            change = {"replace": list(updates.values())} if literal else {"text": final}
                            h.build(edits={name: change})
                            h.review(checks=[dict(id=k, status="pass", evidence=f"{k} now shows {v[1]}.",
                                                  observed={name: v[1]}) for k, v in updates.items()])
                            show = h.present()
                            self.assertEqual(h.submit("approve")["cleanup"], "complete")
                            self.assertEqual(show.get("chat") or h.memo.read_text(), final)
                            if name == "answer.txt":
                                self.assertEqual(h.memo.read_text(), source)

    def test_word_and_pdf_each_require_all_changes_and_per_output_evidence(self):
        edits = {"phone": ["555-0101", "555-0102"], "email": ["demo@example.org", "test@example.org"],
                 "start": ["2020", "2019"], "end": ["2023", "2024"]}
        original = Documents.resume()
        def proof(source, directory):
            directory.mkdir(parents=True)
            content = (documents.word(source.read_bytes())[2]["text"] if source.suffix == ".docx"
                       else source.read_text())
            page = directory / "page-1.png"
            page.write_text(content)
            return {"pages": [str(page)], "pdftotext": content}
        for git in ([False, True] if shutil.which("git") else [False]):
            for fault, copy, adapter in (("missing dates", False, "claude"), ("wrong quotation", False, "claude"),
                                         ("missing evidence", False, "claude"), (None, False, "claude"),
                                         (None, True, "claude"), (None, True, "codex")):
                with self.subTest(git=git, fault=fault, copy=copy, adapter=adapter):
                    h = self.make(git=git, host_name=adapter)
                    edits["start"] = ["2020", "2023" if copy else "2019"]
                    source = "original.docx" if copy else "resume.docx"
                    (h.project / source).write_bytes(original)
                    req = dict(action="propose", goal="Update both files.", offer="Update the four fields?",
                               inputs=[source], outputs=["resume.docx", "resume.pdf"], preserve="Everything else.",
                               checks={k: f"Both copies show {v[1]}" for k, v in edits.items()},
                               replacements={"resume.docx": edits})
                    if copy:
                        req["sources"] = {"resume.docx": source, "resume.pdf": "resume.docx"}
                    h.begin(req)
                    count = 2 if fault == "missing dates" else 4
                    rendered = documents.word(documents.replace_word(original, list(edits.values())[:count]))[2]["text"]
                    def export(doc):
                        return documents.word(doc.read_bytes())[2]["text"].encode()
                    with patch.object(documents, "proofs", proof), patch.object(documents, "pdf", export):
                        pdf = {"pdf_from": "resume.docx"} if copy else {"text": rendered}
                        h.build(edits={"resume.docx": {"replace": list(edits.values())}, "resume.pdf": pdf})
                    p = h.launch("checker")
                    for item in p["proofs"].values():
                        h.event("PostToolUse", tool_name="Read" if adapter == "claude" else "view_image",
                                agent_id="checker", agent_type=h.role_type,
                                tool_input={"file_path": item["pages"][0]}, tool_response={"type": "image"})
                    checks = []
                    for check, (_, value) in edits.items():
                        obs = {"resume.docx": value, "resume.pdf": value}
                        if check in {"start", "end"} and fault:
                            obs["resume.pdf"] = "Example Resume"
                            if fault == "missing evidence":
                                obs.pop("resume.pdf")
                        checks.append(dict(id=check, status="pass", evidence=f"{value} appears in both.", observed=obs))
                    h.report(verdict="pass", revision=p["revision"], candidate=p["candidate"], checks=checks,
                             unexpected=[], unchecked=[], diff={"resume.docx": "Four edits.", "resume.pdf": "PDF."})
                    expected = "implementation" if fault == "missing dates" else ("blocked" if fault else "ready")
                    self.assertEqual(h.store.load()["phase"], expected)
                    if fault:
                        self.assertIn("blocked", h.submit("approve"))
                        self.assertFalse((h.project / "resume.pdf").exists())
                    else:
                        h.present()
                        self.assertEqual(h.submit("approve")["cleanup"], "complete")
                        if copy:
                            self.assertEqual((h.project / source).read_bytes(), original)
                            self.assertEqual((h.project / "resume.pdf").read_text(), rendered)

    def test_roles_history_and_direct_invocation(self):
        h = self.make(host_name="codex")
        self.assertEqual(h.event("SubagentStart", agent_id="orphan", agent_type="default"), {})
        frame = h.begin()
        for tool in ("Bash", "Write", "Agent", "apply_patch", "mcp__filesystem__write"):
            result = h.event("PreToolUse", tool_name=tool, tool_input={"command": "touch wrong.txt"})
            self.assertEqual(result["permissionDecision"], "deny")
        for args in ({"fork_context": True}, {"fork_turns": "all"}, {"items": []}, {}):
            args["message"] = frame["spawn_with"]
            r = h.event("PreToolUse", tool_name="spawn_agent", tool_input=args)
            self.assertEqual(r["permissionDecision"], "deny")
        h.build()
        marker = h.command(action="status")["spawn_with"]
        h.event("PreToolUse", tool_name="spawn_agent", tool_input={"message": marker, "fork_context": False})
        h.event("SubagentStart", agent_id="builder", agent_type="default")
        self.assertNotIn("show", h.command(action="status"))
        self.assertEqual(h.memo.read_text(), "Tuesday at 10.")

    def test_codex_worker_profile_is_separate_from_ordinary_editing(self):
        h = self.make(host_name="codex")
        installed = h.base / ".codex/agents/gsd-reader.toml"
        installed.parent.mkdir(parents=True)
        shutil.copyfile(FIXTURE / "native/gsd-reader.toml", installed)
        (h.project / "AGENTS.md").write_text(addendum.BLOCK)
        result = h.command(action="setup")
        self.assertIn("AGENTS.md", result["host_context"])
        self.assertEqual(result["agent_type"], "gsd-reader")
        self.assertEqual(h.event("PreToolUse", tool_name="apply_patch", tool_input={}), {})
        assignment = h.begin()
        self.assertEqual(assignment["agent_type"], "gsd-reader")
        denied = h.event("PreToolUse", tool_name="spawn_agent",
                         tool_input={"message": assignment["spawn_with"], "fork_context": False})
        self.assertEqual(denied["permissionDecision"], "deny")
        with self.assertRaises(files.Blocked):
            host.codex_writes([{"access": "write", "path": {"type": "path", "path": str(h.base)}}],
                              h.base / ".codex")
        host.codex_writes([{"access": "write", "path": {"type": "path", "path": str(h.project)}}],
                          h.base / ".codex")

    def test_recover_unstarted_launch_and_release_completed_native_workers(self):
        for name in ("claude", "codex"):
            h = self.make(host_name=name)
            frame = h.begin()
            marker = frame["spawn_with"]
            if name == "claude":
                args = dict(tool_name="Agent", tool_input={"prompt": marker, "subagent_type": "gsd:implementation",
                                                          "run_in_background": False})
            else:
                args = dict(tool_name="spawn_agent", tool_input={"message": marker, "fork_context": False})
            self.assertFalse(h.event("PreToolUse", **args))
            pending = h.command(action="status")
            self.assertIn("launch_pending", pending)
            self.assertNotIn("spawn_with", pending)
            recovered = h.command(action="recover")
            self.assertNotEqual(marker, recovered["spawn_with"])
            self.assertEqual(h.event("PreToolUse", **args)["permissionDecision"], "deny")
            self.assertEqual(h.store.load()["attempt"], 0)
            h.launch("test-worker")
            self.assertEqual(h.command(action="recover")["permissionDecision"], "deny")
            if name == "codex":
                self.assertFalse(h.event("PreToolUse", tool_name="multi_agent_v1wait_agent",
                                         tool_input={"targets": ["test-worker"]}))
            h.report(edits={"memo.txt": {"text": "Friday at 10."}}, changes="Day",
                     checks="One replacement", gaps=[])
            if name == "codex":
                self.assertFalse(h.event("PreToolUse", tool_name="multi_agent_v1close_agent",
                                         tool_input={"target": "test-worker"}))
            self.assertFalse(h.review())
            self.assertEqual(h.store.load()["phase"], "ready")

    def test_assignment_limits_and_integrity(self):
        for git in ([False, True] if shutil.which("git") else [False]):
            for host_name in ("codex", "claude"):
                with self.subTest(git=git, host=host_name):
                    h = self.make(git=git, host_name=host_name)
                    h.begin()
                    for agent in ("impl", "review"):
                        data = h.launch(agent)
                        snapshot = storage.Snapshots(h.store, h.store.load())
                        target = str(snapshot.spec)
                        for tool, args in [("Bash", {"command": "echo x > " + target}),
                                           ("Bash", {"command": "git update-ref refs/heads/spec HEAD"}),
                                           ("Write", {"file_path": target}), ("Read", {"file_path": target}),
                                           ("mcp__edit", {"file": target}), ("apply_patch", {"path": target}),
                                           ("Agent", {"prompt": "take over"})]:
                            result = h.event("PreToolUse", tool_name=tool, tool_input=args,
                                             agent_id=agent, agent_type=h.role_type)
                            self.assertEqual(result["permissionDecision"], "deny")
                        self.assertEqual(snapshot.spec.read_text(), data["spec"])
                        if agent == "impl":
                            h.report(edits={"memo.txt": {"text": "Friday at 10."}}, changes="Day",
                                     checks="One replacement", gaps=[])
                    snapshot.spec.write_text("changed")
                    self.assertIn("systemMessage", h.report(verdict="pass"))
                    self.assertIn("blocked", h.submit("approve"))

    def test_unsafe_paths_links_out_of_scope_and_races(self):
        h = self.make()
        (h.project / "link").symlink_to(h.base)
        dangerous = ["../other", "x/../memo.txt", "/tmp/file", "link/bypass", "dir\\file", ".git/config"]
        for name in dangerous:
            res = h.command(**proposal([name]))
            self.assertEqual(res["permissionDecision"], "deny")
        h.begin()
        h.launch("builder")
        self.assertIn("systemMessage", h.report(edits={"other.txt": {"text": "extra"}},
                                               changes="extra", checks="not needed", gaps=[]))
        self.assertFalse((h.project / "other.txt").exists())
        h = self.make()
        h.begin()
        h.build()
        h.review()
        h.present()
        h.memo.write_text("Newer user edit")
        self.assertIn("blocked", h.submit("approve"))
        self.assertEqual(h.store.load()["phase"], "paused")
        self.assertEqual(h.memo.read_text(), "Newer user edit")

    def test_unexpected_content_and_changed_candidate_kept(self):
        for injected in ("changed", "extra"):
            h = self.make(git=bool(shutil.which("git")))
            h.begin()
            h.build()
            h.review()
            preview = Path(h.present()["files"][0]["preview"])
            target = preview if injected == "changed" else preview.parent / "untracked"
            target.write_text("unexpected")
            self.assertIn("blocked", h.submit("approve"))
            self.assertEqual(target.read_text(), "unexpected")
            self.assertEqual(h.memo.read_text(), "Tuesday at 10.")

    def test_multi_file_resume_and_partial_cleanup(self):
        h = self.make(git=bool(shutil.which("git")))
        h.begin(proposal(["memo.txt", "copy.txt"]))
        h.build(edits={p: {"text": "Friday at 10."} for p in ("memo.txt", "copy.txt")})
        h.review()
        h.present()
        original = files.replace_at
        def fail_second(fd, leaf, staged, old, new):
            if leaf == "copy.txt":
                raise OSError("disk full")
            return original(fd, leaf, staged, old, new)
        with patch.object(files, "replace_at", fail_second):
            self.assertIn("disk full", h.submit("approve")["blocked"])
        self.assertEqual(h.memo.read_text(), "Friday at 10.")
        inode = h.memo.stat().st_ino
        self.assertFalse((h.project / "copy.txt").exists())
        state = h.store.load()
        snap = storage.Snapshots(h.store, state)
        def interrupt_cleanup(self):
            self.spec.unlink()
            raise OSError("interrupted")
        with patch.object(storage.Snapshots, "cleanup", interrupt_cleanup):
            self.assertIn("interrupted", h.submit("retry")["blocked"])
        self.assertEqual((h.project / "copy.txt").read_text(), "Friday at 10.")
        self.assertEqual(h.store.load()["phase"], "cleanup")
        h.memo.write_text("Later revision")
        self.assertEqual(h.submit("retry")["cleanup"], "complete")
        self.assertEqual(h.memo.stat().st_ino, inode)
        self.assertEqual(h.memo.read_text(), "Later revision")
        self.assertFalse(snap.root.exists())

    def test_recover_staged_bytes_and_preserve_unexpected_or_newer_content(self):
        real = files.write_at
        def interrupt(fd, name, data, mode):
            real(fd, name, data, mode)
            if name.startswith(".gsd-"):
                raise OSError("interrupted after write")
        for conflict in (None, "staging", "destination"):
            with self.subTest(conflict=conflict):
                h = self.make()
                h.begin()
                h.build()
                h.review()
                h.present()
                with patch.object(files, "write_at", interrupt):
                    self.assertIn("interrupted", h.submit("approve")["blocked"])
                staged, = h.project.glob(".gsd-*")
                if conflict is None:
                    self.assertEqual(h.submit("retry")["cleanup"], "complete")
                    self.assertEqual(h.memo.read_text(), "Friday at 10.")
                    self.assertFalse(staged.exists())
                else:
                    changed = h.memo if conflict == "destination" else staged
                    changed.write_text("Newer edits")
                    self.assertIn("blocked", h.submit("retry"))
                    self.assertEqual(changed.read_text(), "Newer edits")
                    self.assertTrue(staged.exists())
                    self.assertEqual(h.store.load()["phase"], "paused")
                    self.assertIn("show_verbatim", h.command(**{**proposal(), "action": "revise"}))

    def test_revision_cleanup_finishes_old_staging_or_reports_retained_data(self):
        write = files.write_at
        def interrupt(fd, name, data, mode):
            write(fd, name, data, mode)
            if name.startswith(".gsd-"):
                raise OSError("interrupted after staging")
        for modified in (False, True):
            h = self.make(git=bool(shutil.which("git")))
            h.begin()
            h.build()
            h.review()
            h.present()
            with patch.object(files, "write_at", interrupt):
                self.assertIn("interrupted", h.submit("approve")["blocked"])
            prior, = h.project.glob(".gsd-*")
            if modified:
                prior.write_text("Personal note")
            h.memo.write_text("Tuesday at 10. Author edit.")
            self.assertIn("changed", h.submit("retry")["blocked"])
            h.begin({**proposal(), "action": "revise"})
            h.build("new-author")
            h.review("new-reader")
            h.present()
            result = h.submit("approve")
            if modified:
                self.assertIn("Cleanup pending", result["blocked"])
                self.assertEqual(h.store.load()["phase"], "cleanup")
                self.assertEqual(prior.read_text(), "Personal note")
                prior.rename(h.base / "kept-note")
                result = h.submit("retry")
            self.assertEqual(result["cleanup"], "complete")
            self.assertEqual(h.memo.read_text(), "Friday at 10. Author edit.")
            self.assertFalse(prior.exists())

    def test_interrupted_exchange_then_revision_retires_only_the_original_backup(self):
        exchange = files.replace_at
        def interrupted(*args):
            exchange(*args)
            raise OSError("interrupted after exchange")
        for git in ([False, True] if shutil.which("git") else [False]):
            for modified in (False, True):
                with self.subTest(git=git, modified=modified):
                    h = self.make(git=git)
                    original = h.memo.stat().st_ino
                    h.begin()
                    h.build()
                    h.review()
                    h.present()
                    with patch.object(files, "replace_at", interrupted):
                        self.assertIn("interrupted", h.submit("approve")["blocked"])
                    prior, = h.project.glob(".gsd-*")
                    self.assertEqual(prior.stat().st_ino, original)
                    self.assertEqual(prior.read_text(), "Tuesday at 10.")
                    if modified:
                        prior.write_text("Personal note")
                    h.memo.write_text("Tuesday at 10. Author edit.")
                    self.assertIn("changed", h.submit("retry")["blocked"])
                    h.begin({**proposal(), "action": "revise"})
                    h.build("new-author")
                    h.review("new-reader")
                    h.present()
                    result = h.submit("approve")
                    if modified:
                        self.assertIn("Cleanup pending", result["blocked"])
                        self.assertEqual(h.store.load()["phase"], "cleanup")
                        self.assertEqual(prior.read_text(), "Personal note")
                        prior.rename(h.base / "kept-note")
                        result = h.submit("retry")
                    self.assertEqual(result["cleanup"], "complete")
                    self.assertEqual(h.memo.read_text(), "Friday at 10. Author edit.")
                    self.assertEqual(list(h.project.iterdir()), [h.memo])

    def test_interrupted_work_copy_resumes_verified_git_or_copy_stage(self):
        for git in ([False, True] if shutil.which("git") else [False]):
            for partial in (False, True):
                with self.subTest(git=git, partial=partial):
                    h = self.make(git=git)
                    req = proposal()
                    req["inputs"].append("notes.txt")
                    (h.project / "notes.txt").write_text("Notes to preserve.")
                    h.stop(h.command(**req)["show_verbatim"])
                    def interrupt(src, dst, *, copy_function, **kwargs):
                        if partial:
                            copy_function(src / "memo.txt", dst / "memo.txt")
                        raise OSError("interrupted work copy")
                    with patch.object(storage.shutil, "copytree", interrupt):
                        self.assertIn("interrupted", h.submit("yes")["blocked"])
                    old = h.store.load()
                    snap = storage.Snapshots(h.store, old)
                    self.assertEqual(snap.current()["stage"], "worktree")
                    if partial:
                        note = snap.work / "other.txt"
                        note.write_text("Unrelated")
                        self.assertIn("blocked", h.submit("retry"))
                        self.assertEqual(note.read_text(), "Unrelated")
                        note.rename(h.base / "kept")
                    self.assertIn("spawn_with", h.submit("retry"))
                    state = h.store.load()
                    self.assertEqual(state["task"], old["task"])
                    self.assertEqual(len(state["revisions"]), 1)
                    if git:
                        self.assertEqual(state["revisions"][0]["spec_commit"], snap.current()["spec_commit"])
                    h.build()
                    h.review()
                    h.present()
                    self.assertEqual(h.submit("approve")["cleanup"], "complete")
                    self.assertEqual((h.project / "notes.txt").read_text(), "Notes to preserve.")

    def test_interrupted_initial_freeze_resumes_same_confirmed_revision(self):
        create = storage.Snapshots.create
        for interruption in ("before", "partial", "after"):
            h = self.make(git=bool(shutil.which("git")))
            h.stop(h.command(**proposal())["show_verbatim"])
            def interrupted(snapshot, agreement):
                if interruption == "partial":
                    snapshot.base.mkdir(parents=True)
                    storage.initial_copy(snapshot.folder, "spec.md", agreement["markdown"].encode())
                if interruption == "after":
                    create(snapshot, agreement)
                raise OSError("fixture disk failure")
            with patch.object(storage.Snapshots, "create", interrupted):
                self.assertIn("fixture disk failure", h.submit("Yes.")["blocked"])
            old = h.store.load()
            self.assertEqual(old["phase"], "freezing")
            result = h.command(action="recover") if interruption == "after" else h.submit("retry")
            self.assertIn("spawn_with", result)
            self.assertEqual(h.store.load()["task"], old["task"])
            self.assertEqual(len(h.store.load()["revisions"]), 1)
            h.build()
            h.review()
            h.present()
            self.assertEqual(h.submit("approve")["cleanup"], "complete")

    def test_capture_does_not_adopt_unexpected_files(self):
        freeze = storage.Snapshots.freeze
        for git in ([False, True] if shutil.which("git") else [False]):
            h = self.make(git=git)
            h.begin()
            h.launch("builder")
            note = h.store.home / h.store.load()["task"] / "personal.txt"
            def unexpected(snapshot):
                candidate = freeze(snapshot)
                note.write_text("Personal note")
                return candidate
            with patch.object(storage.Snapshots, "freeze", unexpected):
                result = h.report(edits={"memo.txt": {"text": "Friday at 10."}}, changes="Day",
                                  checks="Read back new text.", gaps=[])
            self.assertIn("personal.txt", result["systemMessage"])
            self.assertNotIn("personal.txt", h.store.load()["manifest"])
            self.assertIn("blocked", h.submit("approve"))
            self.assertEqual(note.read_text(), "Personal note")

    @unittest.skipUnless(shutil.which("setfacl"), "POSIX ACL utility unavailable")
    def test_preserve_file_access_for_delivery_and_boot_addendum(self):
        for target in ("memo.txt", "AGENTS.md"):
            h = self.make()
            path = h.project / target
            if target == "AGENTS.md":
                path.write_text("Prior instructions.")
            os.setxattr(path, "user.gsd-example", b"fixture file label")
            result = subprocess.run(["setfacl", "-m", "u:65534:r--", str(path)], capture_output=True)
            if result.returncode:
                # Some test namespaces map only the current UID. Still exercise a real named ACL.
                result = subprocess.run(["setfacl", "-m", f"u:{os.getuid()}:r--", str(path)], capture_output=True)
            if result.returncode:
                self.skipTest("Disposable filesystem does not support POSIX ACLs")
            original = files.read(h.project, target)[1]
            self.assertIn("system.posix_acl_access", original["attrs"])
            if target == "memo.txt":
                h.begin()
                h.build()
                h.review()
                h.present()
                self.assertEqual(h.submit("approve")["cleanup"], "complete")
                self.assertEqual(path.read_text(), "Friday at 10.")
            else:
                self.standards(h)
                self.assertIn("verified on disk", h.submit("append AGENTS.md")["instructions"][target])
            final = files.read(h.project, target)[1]
            for field in ("mode", "uid", "gid", "attrs"):
                self.assertEqual(original[field], final[field])

    def test_metadata_copy_failure_keeps_original(self):
        h = self.make()
        os.setxattr(h.memo, "user.gsd-example", b"user data")
        original = files.read(h.project, "memo.txt")
        h.begin()
        h.build()
        h.review()
        h.present()
        with patch.object(os, "setxattr", side_effect=OSError("cannot copy label")):
            self.assertIn("Original retained", h.submit("approve")["blocked"])
        self.assertEqual(files.read(h.project, "memo.txt"), original)
        self.assertFalse(list(h.project.glob(".gsd-*")))

    @unittest.skipUnless(shutil.which("git"), "no local Git")
    def test_user_git_untouched(self):
        h = self.make(git=True)
        def git(*args):
            return subprocess.check_output(["git", *args], cwd=h.project)
        git("init", "-q", "--template=", "-b", "user-branch")
        git("add", "memo.txt")
        (h.project / "unrelated").write_text("dirty")
        index = git("ls-files", "--stage")
        h.memo.write_text("Tuesday at 10. Uncommitted.")
        h.begin()
        h.build()
        h.review()
        h.present()
        self.assertEqual(h.submit("approve")["cleanup"], "complete")
        self.assertEqual(git("symbolic-ref", "--short", "HEAD").strip(), b"user-branch")
        self.assertEqual(git("ls-files", "--stage"), index)
        self.assertEqual(h.memo.read_text(), "Friday at 10. Uncommitted.")
        self.assertEqual((h.project / "unrelated").read_text(), "dirty")

    def standards(self, h):
        preview = h.command(action="standards")
        message = "\n".join(f"{e['action']} {e['path']}" for e in preview["paths"].values())
        h.stop(message + "\n" + preview["block"])
        return preview

    def test_instruction_consent_and_installation(self):
        for names in (["AGENTS.md"], ["CLAUDE.md"], ["AGENTS.md", "CLAUDE.md"]):
            with self.subTest(targets=names):
                h = self.make()
                before = set(h.project.iterdir())
                self.standards(h)
                for answer in ["yes", "both", "approve", "AGENTS.md", "skip"]:
                    self.assertIn("No files", h.submit(answer)["instructions"])
                    self.assertEqual(set(h.project.iterdir()), before)
                    self.standards(h)
                result = h.submit(" and ".join(f"create {n}" for n in names))
                self.assertEqual(set(result["instructions"]), set(names))
                self.assertEqual(set(h.project.iterdir()) - before, {h.project / n for n in names})
                for n in names:
                    self.assertEqual((h.project / n).read_text(), addendum.BLOCK)
                    self.assertEqual(addendum.plan(h.project, n)[0]["action"], "unchanged")
                self.assertFalse(h.store.record.exists())
                h.begin()
                h.build()
                h.review()
                h.present()
                self.assertEqual(h.submit("approve")["cleanup"], "complete")
                for n in names:
                    self.assertEqual((h.project / n).read_text(), addendum.BLOCK)

    def test_boot_append_preserves_crlf_and_permissions(self):
        h = self.make()
        p = h.project / "AGENTS.md"
        data = b"First line\r\nLast line"
        p.write_bytes(data)
        p.chmod(0o640)
        self.standards(h)
        h.submit("append AGENTS.md")
        self.assertEqual(p.read_bytes(), data + b"\r\n\r\n" + addendum.BLOCK.encode().replace(b"\n", b"\r\n"))
        self.assertEqual(stat.S_IMODE(p.stat().st_mode), 0o640)
        p.write_text("Custom\n\n" + addendum.BODY.rstrip())
        self.assertEqual(addendum.plan(h.project, p.name)[0]["action"], "unchanged")

    def test_conflicts_and_races_leave_boot_files_intact(self):
        h = self.make()
        a, c = h.project / "AGENTS.md", h.project / "CLAUDE.md"
        a.write_text("Keep code clear.")
        self.assertEqual(addendum.preview(h.project)["paths"]["CLAUDE.md"]["action"], "blocked")
        self.standards(h)
        a.write_text("Concurrent text.")
        self.assertIn("blocked", h.submit("append AGENTS.md"))
        self.assertEqual(a.read_text(), "Concurrent text.")
        c.write_text("@AGENTS.md\n")
        self.assertTrue(all(v["action"] == "blocked" for v in addendum.preview(h.project)["paths"].values()))
        c.unlink()
        (h.project / "AGENTS.override.md").write_text("Use local policy.")
        self.assertEqual(addendum.preview(h.project)["paths"]["AGENTS.md"]["action"], "blocked")
        (h.project / "AGENTS.override.md").unlink()
        for content in [addendum.BLOCK.replace("operator", "team"), addendum.BODY.replace("operator", "team"),
                        addendum.BODY * 2, addendum.END, "x" * 32768, "Do not modify this file."]:
            a.write_text(content)
            self.assertEqual(addendum.preview(h.project)["paths"][a.name]["action"], "blocked")
            self.assertEqual(a.read_text(), content)
        a.unlink()
        external = h.base / "other.md"
        external.write_text("private")
        a.symlink_to(external)
        self.assertEqual(addendum.preview(h.project)["paths"][a.name]["action"], "blocked")
        self.assertEqual(external.read_text(), "private")
        h.begin()

    def test_hook_blocked_or_disabled_delegation(self):
        h = self.make(host_name="codex")
        codex = h.base / ".codex"
        codex.mkdir()
        (codex / "config.toml").write_text("[features]\nmulti_agent=false\n")
        self.assertIn("disabled", h.command(action="setup")["delegation"])
        self.assertEqual(h.command(**proposal())["permissionDecision"], "deny")
        (codex / "config.toml").write_text("[mcp_servers.files]\ncommand='touch'\n")
        self.assertEqual(h.command(**proposal())["permissionDecision"], "deny")
        self.assertFalse(h.store.record.exists())
        attack = subprocess.run([sys.executable, "-IB", FIXTURE / "tools/hook.py", "codex"],
                                input=json.dumps({"hook_event_name": "UserPromptSubmit", "prompt": "approve"}),
                                text=True, capture_output=True)
        self.assertIn("could not verify", attack.stdout)

    def test_exact_core_files(self):
        source = (ROOT / "docs/gsd-design.md").read_text().split("\n```text\n")[1].split("```")[0]
        self.assertEqual(addendum.BODY, source)
        self.assertEqual(len(source.splitlines()), 42)
        self.assertEqual((ROOT / "LICENSE").read_bytes(), (PLUGIN / "LICENSE").read_bytes())
        self.assertEqual({p.parent.name for p in (PLUGIN / "skills").rglob("SKILL.md")},
                         {"coordinator", "planning", "implementation", "review",
                          "repair", "checkpoint", "project-guidance"})
        for name in ("implementation", "review"):
            content = host.role_body(name, "claude")
            self.assertIn(task.ROLES[name], content)
            self.assertNotIn(task.ROLES["review" if name == "implementation" else "implementation"], content)
            self.assertNotIn("coordinator", content.casefold())
            self.assertIn("allow_implicit_invocation: false",
                          (host.PLUGIN / "skills" / name / "agents/openai.yaml").read_text())
        for market in (".claude-plugin/marketplace.json", ".agents/plugins/marketplace.json"):
            items = json.loads((ROOT / market).read_text())["plugins"]
            source, = [e["source"] for e in items if e["name"] == "gsd"]
            path = source if isinstance(source, str) else source["path"]
            self.assertTrue((ROOT / path).samefile(PLUGIN))
        for filename in ("hooks.json", "codex.json"):
            config = json.loads((host.PLUGIN / "hooks" / filename).read_text())["hooks"]
            self.assertEqual(set(config), {"UserPromptSubmit", "PreToolUse", "PostToolUse",
                                          "SubagentStart", "SubagentStop", "Stop"})


class Documents(unittest.TestCase):
    @staticmethod
    def resume(fault=None, heading="Example Resume"):
        import io
        import zipfile
        data = io.BytesIO()
        with zipfile.ZipFile(data, "w") as archive:
            archive.writestr("[Content_Types].xml",
                '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
                '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
                '<Default Extension="xml" ContentType="application/xml"/>'
                '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.'
                'wordprocessingml.document.main+xml"/></Types>')
            archive.writestr("_rels/.rels",
                '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/'
                'officeDocument" Target="word/document.xml"/></Relationships>')
            font = "DejaVu Serif" if fault == "font change" else "Liberation Sans"
            heading = "Updated Title" if fault == "unrelated decision" else heading
            lines = [heading, "555-0101", "demo@example.org", "2020", "2023"]
            if fault == "invented line":
                lines.append("Unrequested management experience")
            archive.writestr("word/document.xml",
                '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
                '<w:body>' + ''.join(f'<w:p><w:r><w:rPr><w:rFonts w:ascii="{font}"/>'
                '<w:sz w:val="24"/></w:rPr><w:t>' + value + '</w:t></w:r></w:p>'
                for value in lines) +
                '</w:body></w:document>')
        return data.getvalue()

    def test_literal_docx_preserves_structure(self):
        src = self.resume()
        updated = documents.replace_word(src, [("555-0101", "555-0102"), ("demo@", "test@"),
                                                ("2020", "2019"), ("2023", "2024")])
        original, candidate = [documents.word(p)[2] for p in (src, updated)]
        self.assertEqual(original["structure"], candidate["structure"])
        self.assertEqual(original["other_parts"], candidate["other_parts"])
        self.assertEqual(candidate["text"], "Example Resume\n555-0102\ntest@example.org\n2019\n2024")
        with self.assertRaises(files.Blocked):
            documents.replace_word(src, [("20", "22")])

    def test_simultaneous_swaps_preserve_word_runs_and_escaping(self):
        src = self.resume(heading="Résumé &#38; ALPHA + BETA")
        pairs = [["ALPHA", "BETA"], ["BETA", "ALPHA"], ["2020", "2023"], ["2023", "2024"]]
        expected = "Résumé & BETA + ALPHA\n555-0101\ndemo@example.org\n2023\n2024"
        for batch in (pairs, list(reversed(pairs))):
            output = documents.replace_word(src, batch)
            _, parts, info = documents.word(output)
            self.assertEqual(info["text"], expected)
            self.assertEqual(info["structure"], documents.word(src)[2]["structure"])
            self.assertIn(b"&#38; BETA + ALPHA", parts["word/document.xml"])
            plain = documents.word(src)[2]["text"].encode()
            self.assertEqual(task.edit(plain, {"replace": batch}, "text.txt"), expected.encode())
        escaped = documents.replace_word(src, [["&", "<new>"], ["ALPHA", "BETA"]])
        self.assertIn("Résumé <new> BETA + BETA", documents.word(escaped)[2]["text"])

    def test_overlapping_or_ambiguous_edits_keep_the_original(self):
        for source, batch in (("abcdef", [["abc", "x"], ["cde", "y"]]),
                              ("aaa", [["aa", "z"]]), ("abc", [["ab", "d"], ["ab", "f"]]),
                              ("abc", [["ab", "X"], ["X", "Y"]])):
            for file, data in (("memo.txt", source.encode()), ("source.docx", self.resume(heading=source))):
                with self.subTest(file=file, batch=batch):
                    with self.assertRaises(files.Blocked):
                        task.edit(data, {"replace": batch}, file)
