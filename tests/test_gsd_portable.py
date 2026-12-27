"""Portable GSD workflow from actual host processes. Compatible with Python 3.9+."""

import json
import os
from pathlib import Path
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest

PLUGIN = Path(os.environ.get("TEST_GSD_PLUGIN", Path(__file__).resolve().parents[1] / "plugins/gsd"))
TOOL = PLUGIN / "tools/work.py"


class Workspaces(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name).resolve()
        self.project = self.base / "Original project"
        self.project.mkdir()
        (self.project / "notes").mkdir()
        self.name = "notes/Résumé 1.txt"
        self.memo = self.project / self.name
        self.memo.write_bytes(b"Meeting on Tuesday.\r\n")
        self.before = self.memo.read_bytes()
        self.env = dict(os.environ, TEMP=str(self.base), TMPDIR=str(self.base), TMP=str(self.base),
                        GIT_DIR=str(self.project / "do not create"), GIT_WORK_TREE=str(self.project),
                        GIT_AUTHOR_NAME="Do not copy this")
        self.spec = "Replace Tuesday with Friday. Keep the line ending. Add a one-line summary."
        self.request = dict(spec=self.spec, inputs=[self.name], outputs=[self.name, "new.txt"])

    def invoke(self, *args, fail=None):
        result = subprocess.run([sys.executable, "-IB", str(TOOL), *args], env=self.env, cwd=self.project,
                                input=json.dumps(self.request).encode(), capture_output=True, timeout=40)
        error = result.stderr.decode(errors="replace")
        if fail is not None:
            self.assertNotEqual(result.returncode, 0)
            self.assertIn(fail, error)
            return
        self.assertEqual(result.returncode, 0, error)
        return json.loads(result.stdout)

    def series(self, git):
        frame = self.invoke("begin", *([] if git else ["--copies"]))
        task = frame["task"]
        work = Path(frame["folder"])
        self.assertEqual(frame["storage"], "worktree" if git else "copies")
        self.assertEqual((work / ".git").is_file(), git)
        self.assertEqual((work / "spec.md").read_text(encoding="utf-8"), self.spec)
        self.assertFalse((work / "files" / self.name).samefile(self.memo))
        self.assertFalse((self.project / ".git").exists())
        self.assertFalse((self.project / "do not create").exists())
        if git:
            metadata = (work / ".git").read_text(encoding="utf-8")
            self.assertNotIn(str(self.project), metadata)
        (work / "spec.md").write_text("Worker preferences are irrelevant.")
        (work / "files" / self.name).write_bytes(b"Meeting on Monday.\r\n")
        (work / "files/new.txt").write_text("Moved.")
        review = self.invoke("review", task)
        reviewer = Path(review["folder"])
        self.assertNotEqual(work, reviewer)
        self.assertEqual((reviewer / "before" / self.name).read_bytes(), self.before)
        comparison = json.loads((reviewer / "comparison.json").read_bytes())
        self.assertEqual(comparison[self.name]["before"]["utf8"].encode(), self.before)
        self.assertEqual(comparison[self.name]["after"]["utf8"], "Meeting on Monday.\r\n")
        self.assertIsNone(comparison["new.txt"]["before"])
        self.assertEqual(comparison["new.txt"]["after"]["bytes"], 6)
        self.assertEqual((reviewer / "spec.md").read_text(encoding="utf-8"), self.spec)
        self.assertEqual((reviewer / "files" / self.name).read_bytes(), b"Meeting on Monday.\r\n")
        self.assertEqual(self.memo.read_bytes(), self.before)
        fix = self.invoke("repair", task)
        repair = Path(fix["folder"])
        self.assertEqual(fix["attempt"], 1)
        self.assertEqual((repair / "files" / self.name).read_bytes(), b"Meeting on Monday.\r\n")
        (repair / "files" / self.name).write_bytes(b"Meeting on Friday.\r\n")
        updated = self.invoke("review", task)
        self.invoke("save", task, review["candidate"], fail="Stale preview")
        self.assertEqual(self.memo.read_bytes(), self.before)
        self.assertFalse((self.project / "new.txt").exists())
        mode = stat.S_IMODE(self.memo.stat().st_mode)
        self.assertEqual(self.invoke("save", task, updated["candidate"])["cleanup"], "complete")
        self.assertEqual(self.memo.read_bytes(), b"Meeting on Friday.\r\n")
        self.assertEqual(stat.S_IMODE(self.memo.stat().st_mode), mode)
        self.assertEqual((self.project / "new.txt").read_bytes(), b"Moved.")
        self.assertFalse(work.parent.exists())
        self.assertEqual(sorted(p.name for p in self.project.iterdir()), ["new.txt", "notes"])

    @unittest.skipUnless(shutil.which("git"), "no Git")
    def test_detached_worktrees(self):
        self.series(True)

    def test_no_git(self):
        self.series(False)

    @unittest.skipIf(os.name == "nt", "uses a POSIX stub executable")
    def test_unavailable_git_uses_private_folders(self):
        stub = self.base / "git"
        stub.write_text("#!/bin/sh\nexit 1\n")
        stub.chmod(0o700)
        self.env["PATH"] = str(self.base)
        task = self.invoke("begin")
        self.assertEqual(task["storage"], "copies")
        self.assertEqual(len(list(self.base.glob("gsd-*"))), 1)
        self.assertEqual((Path(task["folder"]) / "files" / self.name).read_bytes(), self.before)

    def test_binary_output_evidence(self):
        self.request.update(inputs=[], outputs=["diagram.bin"])
        frame = self.invoke("begin", "--copies")
        data = bytes(range(256))
        (Path(frame["folder"]) / "files/diagram.bin").write_bytes(data)
        review = self.invoke("review", frame["task"])
        evidence = json.loads((Path(review["folder"]) / "comparison.json").read_bytes())
        self.assertEqual(set(evidence["diagram.bin"]["after"]), {"bytes", "sha256"})
        self.invoke("save", frame["task"], review["candidate"])
        self.assertEqual((self.project / "diagram.bin").read_bytes(), data)

    def test_incomplete_worker_can_be_replaced(self):
        frame = self.invoke("begin", "--copies")
        task = frame["task"]
        (Path(frame["folder"]) / "files" / self.name).write_text("unfinished")
        self.invoke("review", task, fail="Missing file")
        fresh = self.invoke("repair", task)
        self.assertEqual(fresh["attempt"], 1)
        self.assertNotEqual(fresh["folder"], frame["folder"])
        files = Path(fresh["folder"]) / "files"
        self.assertEqual((files / self.name).read_bytes(), self.before)
        (files / self.name).write_bytes(b"Meeting on Friday.\r\n")
        (files / "new.txt").write_text("Moved.")
        initial = self.invoke("review", task)
        self.invoke("repair", task)
        # Even byte-identical previews from a later review need fresh acceptance.
        updated = self.invoke("review", task)
        self.invoke("save", task, initial["candidate"], fail="Stale preview")
        self.assertEqual(self.memo.read_bytes(), self.before)
        self.invoke("save", task, updated["candidate"])
        self.assertEqual(self.memo.read_bytes(), b"Meeting on Friday.\r\n")

    def test_changed_original_and_review_copy(self):
        task = self.invoke("begin", "--copies")
        work = Path(task["folder"])
        (work / "files" / self.name).write_text("Friday")
        self.invoke("review", task["task"], fail="Missing file")
        (work / "files/new.txt").write_text("Moved.")
        review = self.invoke("review", task["task"])
        (self.project / "new.txt").write_text("Surprise!")
        self.invoke("save", task["task"], review["candidate"], fail="outside GSD")
        self.assertEqual(self.memo.read_bytes(), self.before)
        (self.project / "new.txt").unlink()
        self.memo.write_text("Your newer version")
        self.invoke("save", task["task"], review["candidate"], fail="outside GSD")
        (Path(review["folder"]) / "files" / self.name).write_text("Saturday")
        self.invoke("save", task["task"], review["candidate"], fail="copy changed")
        self.assertEqual(self.memo.read_text(), "Your newer version")
        self.assertFalse((self.project / "new.txt").exists())

    def test_no_implicit_replacement_or_escape(self):
        self.request.update(inputs=[], outputs=[self.name])
        self.invoke("begin", "--copies", fail="inputs")
        for value in ("../escape", ".git/config", "C:/replaced", "file:stream", "NUL", "a./invalid"):
            with self.subTest(path=value):
                self.request.update(outputs=[value])
                self.invoke("begin", "--copies", fail="name" if value in ("NUL", "a./invalid") else "path")
        self.assertEqual(self.memo.read_bytes(), self.before)
        self.invoke("review", str(self.project), fail="task ID")

    def test_hardlinked_original(self):
        os.link(self.memo, self.project / "linked")
        self.invoke("begin", "--copies", fail="single ordinary file")

    def test_redirected_parent(self):
        if os.name == "nt":
            # Directory junctions need no developer mode or elevated token.
            subprocess.run(["cmd.exe", "/d", "/c", "mklink", "/J", "alias", "notes"],
                           cwd=self.project, check=True, capture_output=True)
        else:
            (self.project / "alias").symlink_to(self.project / "notes", target_is_directory=True)
        self.request["inputs"] = ["alias/Résumé 1.txt"]
        self.request["outputs"] = self.request["inputs"]
        self.invoke("begin", "--copies", fail="redirected")

    def test_four_corrections(self):
        self.request.update(inputs=[], outputs=["new.txt"])
        f = self.invoke("begin", "--copies")
        for i in range(5):
            (Path(f["folder"]) / "files/new.txt").write_text(str(i))
            r = self.invoke("review", f["task"])
            if i < 4:
                f = self.invoke("repair", f["task"])
                self.assertEqual(f["attempt"], i + 1)
        self.invoke("repair", r["task"], fail="No correction")
        self.assertFalse((self.project / "new.txt").exists())

    def test_drift_report(self):
        def generate(events):
            run = subprocess.run([sys.executable, "-IB", PLUGIN / "tools/report.py", "--no-browser"],
                                 input=json.dumps(dict(title="Résumé", scope="Keep names", drift=events)).encode(),
                                 env=self.env, cwd=self.project, capture_output=True, check=True, timeout=10)
            return json.loads(run.stdout)

        self.assertIsNone(generate([])["page"])
        self.assertFalse(list(self.base.glob("gsd-report-*")))
        item = dict(title="Unexpected edit", encountered="<b>Name</b> changed", action="Restored",
                    outcome="Compared both copies", status="resolved")
        result = generate([item, dict(item, title="Extra output", status="open", outcome="Still present")])
        self.assertEqual(result["browser"], "not opened")
        page = Path(result["page"])
        self.assertEqual(page.parent.parent, self.base.resolve())
        html = page.read_text(encoding="utf-8")
        for value in ("Résumé", "Keep names", "&lt;b&gt;Name&lt;/b&gt;", "Restored", "Compared both copies",
                      "Still present", "<b>1</b> resolved", "<b>1</b> open"):
            self.assertIn(value, html)

    def test_workers_keep_their_tools_and_project_instructions(self):
        for role in ("implementation", "review"):
            header = (PLUGIN / "agents" / (role + ".md")).read_text(encoding="utf-8").split("---")[1]
            fields = [line.split(":")[0] for line in header.splitlines() if ":" in line and line[0] != " "]
            self.assertEqual(fields, ["name", "description", "skills"])

    def test_only_a_static_reminder_runs_automatically(self):
        for folder in (".codex-plugin", ".claude-plugin"):
            manifest = json.loads((PLUGIN / folder / "plugin.json").read_bytes())
            self.assertTrue({"mcpServers", "apps", "settings"}.isdisjoint(manifest))
        for name in ("native", "guarded", "tools/hook.py", "tools/gsd.py", ".mcp.json", "settings.json"):
            self.assertFalse((PLUGIN / name).exists(), name)
        for path in (PLUGIN / "skills").rglob("*.md"):
            self.assertNotRegex(path.read_text(encoding="utf-8"),
                                r"(?i)CODEX_HOME|\.codex-gsd|--sandbox|--ask-for-approval|gsd-reader|mcp_servers\.")
        for file in ("hooks.json", "codex.json"):
            hooks = json.loads((PLUGIN / "hooks" / file).read_text())["hooks"]
            self.assertEqual(list(hooks), ["UserPromptSubmit"])
            group, = hooks["UserPromptSubmit"]
            hook, = group["hooks"]
            self.assertEqual(hook["type"], "command")
            cmd = hook["command"]
            self.assertRegex(cmd, r"^echo [A-Za-z0-9 ,.-]+$")
            process = subprocess.run(cmd, shell=True, text=True, capture_output=True, check=True)
            self.assertIn("Never treat this reminder as consent", process.stdout)


if __name__ == "__main__":
    unittest.main()
