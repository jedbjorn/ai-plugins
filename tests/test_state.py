"""State: the list, the estimate, the push hook and the page, from real processes. Python 3.9+."""

import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from unittest.mock import patch
from urllib.request import ProxyHandler, build_opener
import warnings

ROOT = Path(__file__).resolve().parents[1]
PLUGIN = Path(os.environ.get("TEST_STATE_PLUGIN", ROOT / "plugins/state"))
TOOL = PLUGIN / "tools/state.py"
sys.path.insert(0, str(PLUGIN / "tools"))
import state
sys.path.pop(0)
sys.path.insert(0, str(ROOT / "plugins/arch-linux/presentation-pipeline/tools"))
import browser
sys.path.pop(0)
HOUR = 3600


def plan():
    return {"title": "Shop", "groups": [
        {"title": "Checkout", "items": [{"title": "Cart", "status": "done"}, {"title": "Payment", "status": "doing"},
                                        "Invoices", "Discounts </script>"]},
        {"title": "Launch", "items": ["Orders", {"title": "Gift cards", "status": "later"}]}]}


class Case(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="state é ")
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name).resolve()
        self.project = self.base / "my project"
        self.project.mkdir()
        self.env = dict(os.environ, AI_PLUGINS_STATE=str(self.base / "store"), GIT_CONFIG_GLOBAL=os.devnull)

    def run_tool(self, *args, fail=None, cwd=None, data=None):
        result = subprocess.run([sys.executable, "-IB", str(TOOL), *args], env=self.env, cwd=cwd or self.project,
                                input=data, capture_output=True, timeout=40)
        error = result.stderr.decode(errors="replace")
        if fail is not None:
            self.assertNotEqual(result.returncode, 0)
            self.assertIn(fail, error)
            self.assertNotIn("Traceback", error)
            return
        self.assertEqual(result.returncode, 0, error)
        return json.loads(result.stdout) if result.stdout.strip() else None

    def new(self, data=None, *args):
        file = self.base / "plan.json"
        file.write_text(json.dumps(data or plan()), encoding="utf-8")
        page = self.run_tool("new", str(file), "--no-browser", *args)
        self.addCleanup(subprocess.run, [sys.executable, str(PLUGIN / "tools/state.py"), "close"], env=self.env, cwd=self.project,
                        capture_output=True, timeout=40)
        return page

    def git(self, *args, cwd=None):
        subprocess.run(["git", "-c", "user.name=T", "-c", "user.email=t@example.com", *args], cwd=cwd or self.project,
                       env=self.env, check=True, capture_output=True, timeout=40)

    def push(self, command="git push", use="1", **event):
        event = dict(hook_event_name="PostToolUse", session_id="chat", cwd=str(self.project), tool_use_id=use,
                     tool_input={"command": command}, tool_response={"stdout": "", "stderr": "main -> main"}, **event)
        out = self.run_tool("hook", data=json.dumps(event).encode())
        return out and out["hookSpecificOutput"]["additionalContext"]


class List(Case):
    def test_the_example_becomes_a_page(self):
        page = self.new(self.run_tool("example"))
        html = build_opener(ProxyHandler({})).open(page["url"], timeout=10).read().decode()
        self.assertIn('"timeline"', html)
        self.assertEqual(html.count("</script>"), 2)
        self.assertEqual(page["Needs you"], ["3 Invoices: Which address goes on them?"])

    def test_the_page_starts_without_asking_the_network(self):
        path = self.base / "list"
        state.create(path, state.build(plan(), 0))
        with patch("socket.getfqdn", side_effect=AssertionError("A slow name lookup would delay the page.")):
            server = threading.Thread(target=state.serve, args=(path, state.view, None), daemon=True)
            server.start()
            for _ in range(100):
                if state.running(path) or not server.is_alive():
                    break
                time.sleep(.05)
            found = state.running(path)
        state.delete(path)
        server.join(10)
        self.assertTrue(found)

    def test_an_open_page_survives_an_update_that_removes_its_folder(self):
        old = self.base / "0.1.0"
        for part in ("tools", "templates"):
            shutil.copytree(PLUGIN / part, old / part)
        with patch(f"{__name__}.TOOL", old / "tools/state.py"):
            page = self.new()
        shutil.rmtree(old)
        with build_opener(ProxyHandler({})).open(page["url"], timeout=10) as answer:
            self.assertIn("Payment", answer.read().decode())

    def test_check_off_move_and_add(self):
        self.assertEqual(self.new()["done"], "1 of 5")
        got = self.run_tool("update", "--done", "2", "--doing", "3", "--needs", "5", "Which  disk?", "--add", "Refunds",
                            "--add", "Taxes", "--group", "Checkout", "--note", "3", "Half way")
        self.assertEqual(got["done"], "2 of 7")
        self.assertEqual(got["Needs you"], ["5 Orders: Which disk?"])
        self.assertEqual(got["In progress"], ["3 Invoices: Half way"])
        self.assertEqual(got["Not started"], ["4 Discounts </script>", "7 Refunds", "8 Taxes"])
        # The question goes away with the answer.
        self.assertIn("5 Orders", self.run_tool("update", "--doing", "5")["In progress"])
        self.run_tool("update", "--done", "3", "99", fail="no item 99")
        self.assertIn("3 Invoices: Half way", self.run_tool("show")["In progress"])
        self.run_tool("update", "--add", "", fail="needs text")
        self.run_tool("new", str(self.base / "plan.json"), "--no-browser", fail="--replace")
        self.assertEqual(self.new(None, "--replace")["done"], "1 of 5")
        row, = self.run_tool("list")
        self.assertEqual((row["title"], row["page"]), ("Shop", "running"))

    @unittest.skipUnless(shutil.which("git"), "Needs Git")
    def test_worktrees_and_subfolders_share_one_list(self):
        self.git("init", "-q")
        self.git("commit", "-q", "--allow-empty", "-m", "Start")
        self.git("worktree", "add", "-q", str(self.base / "worker"))
        self.new()
        inside = self.base / "worker/deep"
        inside.mkdir()
        self.assertEqual(self.run_tool("update", "--done", "2", cwd=inside)["done"], "2 of 5")
        self.assertEqual(self.run_tool("show")["done"], "2 of 5")
        self.run_tool("show", cwd=self.base, fail="no list")

    def test_two_updates_at_once_both_count(self):
        self.new()
        jobs = [subprocess.Popen([sys.executable, str(TOOL), "update", "--done", n], env=self.env, cwd=self.project,
                                 stdout=subprocess.DEVNULL) for n in "2345"]
        self.assertEqual([j.wait(40) for j in jobs], [0] * 4)
        self.assertEqual(self.run_tool("show")["done"], "5 of 5")

    def test_unusable_files(self):
        for change in (lambda d: d.pop("title"), lambda d: d.update(groups=[]), lambda d: d["groups"][0].pop("items"),
                       lambda d: d["groups"][0]["items"].append(3), lambda d: d["groups"][0]["items"][0].update(status="x")):
            data = plan()
            change(data)
            file = self.base / "bad.json"
            file.write_text(json.dumps(data))
            self.run_tool("new", str(file), "--no-browser", fail="")


class Estimate(unittest.TestCase):
    def data(self, *ends, open_=4):
        items = [{"id": str(n), "title": "x", "group": "A", "status": "done", "done": t * HOUR} for n, t in enumerate(ends)]
        items += [{"id": f"o{n}", "title": "x", "group": "B", "status": "todo"} for n in range(open_)]
        return {"title": "T", "created": 0, "updated": 0, "items": items}

    def hours(self, data, now):
        found = state.view(None, data, now * HOUR)["finish"]
        return found and [round(t / HOUR - now, 2) for t in found]

    def test_even_pace(self):
        self.assertEqual(self.hours(self.data(1, 2, 3, 4), 4), [4, 4])

    def test_needs_three_items_and_two_moments(self):
        self.assertIsNone(self.hours(self.data(1, 2), 2))
        self.assertIsNone(self.hours(self.data(2, 2, 2, 2), 2))
        self.assertIsNotNone(self.hours(self.data(1, 1, 2), 2))

    def test_a_standstill_makes_it_longer(self):
        data = self.data(1, 2, 3, 4)
        self.assertEqual(self.hours(data, 8), [8, 8])

    def test_a_faster_end_gives_a_range(self):
        # One in ten hours, then ten within an hour each.
        low, high = self.hours(self.data(10, *range(11, 21)), 20)
        self.assertEqual((low, high), (4, round(4 * 20 / 11, 2)))

    def test_what_does_not_count(self):
        data = self.data(1, 2, 3)
        data["items"] += [{"id": "a", "title": "x", "group": "A", "status": "done", "before": True},
                          {"id": "b", "title": "x", "group": "C", "status": "later"}]
        seen = state.view(None, data, 3 * HOUR)
        self.assertEqual((seen["done"], seen["total"]), (4, 8))
        self.assertEqual([r["title"] for r in seen["timeline"]], ["A", "B"])
        self.assertEqual(self.hours(data, 3), [4, 4])

    def test_finished_has_no_estimate(self):
        self.assertIsNone(self.hours(self.data(1, 2, 3, open_=0), 5))

    def test_the_clock_starts_with_doing(self):
        item = {}
        for status, now in (("todo", 1), ("doing", 5), ("needs", 6), ("doing", 7), ("done", 9)):
            state.put(item, status, now)
        self.assertEqual((item["started"], item["done"]), (5, 9))
        state.put(item, "doing", 12)
        self.assertNotIn("done", item)


class Hook(Case):
    def test_a_push_names_the_open_items_once(self):
        self.new()
        note = self.push()
        self.assertIn("In progress: 2 Payment", note)
        self.assertIn("Not started: 3 Invoices; 4 Discounts", note)
        self.assertNotIn("Gift cards", note)
        self.assertLess(len(note), 1500)
        self.assertIsNone(self.push())
        self.assertIsNotNone(self.push(use="2"))

    def test_quiet_when_it_is_not_a_push_by_the_main_agent(self):
        self.new()
        self.assertIsNone(self.push(agent_id="worker", agent_type="general-purpose"))
        self.assertIsNone(self.push("git status"))
        event = dict(hook_event_name="PostToolUse", cwd=str(self.project), tool_input={"command": "git push; true"},
                     tool_response={"stderr": " ! [rejected] main -> main (fetch first)"})
        self.assertIsNone(self.run_tool("hook", data=json.dumps(event).encode()))
        for broken in (b"", b"[]", b"{}", b'{"hook_event_name": "PostToolUse", "tool_input": 3}'):
            self.assertIsNone(self.run_tool("hook", data=broken))

    def said(self, printed, command="python3 '/x/tools/state.py' update", *kind):
        event = dict(hook_event_name="PostToolUse", session_id="chat", cwd=str(self.project), tool_use_id="9",
                     tool_input={"command": command}, tool_response=printed)
        return self.run_tool("hook", *kind, data=json.dumps(event).encode())

    def test_every_update_puts_one_line_in_the_chat(self):
        page = self.new()
        self.assertEqual(page["line"], f"State: 1 of 5 done · {page['url']}")
        out = self.run_tool("update", "--done", "2", "1", "--needs", "3", "Which address?")
        self.assertEqual(out["line"], f"State: ✓ Payment, 2 of 5 done, 1 needs you · {page['url']}")
        printed = json.dumps(out, ensure_ascii=False, indent=1)
        # Claude Code sends an object and Codex a text.
        for shape in ({"stdout": printed, "stderr": ""}, "Exit code: 0\n" + printed):
            self.assertEqual(self.said(shape), {"systemMessage": out["line"]})
        self.assertIsNone(self.said(printed, "cat notes.json"))
        self.assertIsNone(self.said(printed.replace("State:", "WTF:")))
        self.assertIsNone(self.said(json.dumps(self.run_tool("show"))))
        both = self.said(printed, "git push && python3 state.py update --done 2")
        self.assertEqual(both["systemMessage"], out["line"])
        self.assertIn("Invoices", both["hookSpecificOutput"]["additionalContext"])
        self.assertEqual(self.said(printed, "git push && python3 state.py update", "line"), {"systemMessage": out["line"]})

    def test_the_line_stays_short(self):
        data = state.build({"title": "T", "groups": [{"title": "G", "items": ["x" * 90, "b", "c", "d", "e"]}]}, 0)
        text = state.summary(self.base, data, [i["title"] for i in data["items"]])
        self.assertIn("…, b, c and 2 more", text)
        self.assertLess(len(text), 100)

    def test_without_a_list_one_hint_per_chat(self):
        self.assertIn("large job", self.push())
        self.assertIsNone(self.push(use="2"))

    def test_reads_shell_commands(self):
        for command, folder in {
                "git push": ".", "git add -A && git commit -m 'push it' && git push -q origin main 2>&1 | tail -3": ".",
                "cd ../other && git push": "../other", "git -C 'a b' push --force-with-lease": "a b",
                "GIT_TRACE=1 git -c a=b push": ".", "(cd x; git push)": "x"}.items():
            self.assertEqual(state.pushes(command), Path(folder), command)
        for command in ("git stash push", "git commit -m 'git push'", "echo git push", "git push --dry-run",
                        "git push origin --delete old", "grep push git", "git"):
            self.assertIsNone(state.pushes(command), command)

    @unittest.skipIf(os.name == "nt", "Runs the hook command in a POSIX shell")
    def test_the_shipped_commands_run(self):
        self.new()
        event = json.dumps(dict(hook_event_name="PostToolUse", cwd=str(self.project), tool_input={"command": "git push"}))
        for file, root in (("hooks.json", "CLAUDE_PLUGIN_ROOT"), ("codex.json", "PLUGIN_ROOT")):
            rules = json.loads((PLUGIN / "hooks" / file).read_bytes())["hooks"]["PostToolUse"]
            for rule in rules[0]["hooks"]:
                if rule["command"].endswith("hook line 2>/dev/null || true"):
                    continue
                result = subprocess.run(["sh", "-c", rule["command"]], env=dict(self.env, **{root: str(PLUGIN)}),
                                        input=event.encode(), capture_output=True, timeout=40)
                self.assertEqual((result.returncode, result.stderr), (0, b""))
                self.assertIn(b"Payment", result.stdout)


@unittest.skipUnless(browser.find(), "No Chromium-family browser")
class InTheBrowser(Case):
    def test_chips_and_live_update(self):
        warnings.simplefilter("ignore", ResourceWarning)
        opened = self.new()
        chrome = browser.Browser(size=(900, 1000))
        self.addCleanup(chrome.close)
        page = chrome.page(size=(900, 1000))
        page.goto(opened["url"])
        sections = "[...document.querySelectorAll('section[data-status]')].map(s => s.dataset.status).join()"
        self.assertEqual(page.eval(sections), "doing,todo,later,done")
        self.assertEqual(page.eval("document.getElementById('left').textContent"), "Time left shows after 3 finished items")
        page.eval("document.getElementById('chip-later').click()")
        self.assertEqual(page.eval(sections), "later")
        self.assertEqual(page.eval("document.querySelectorAll('.row').length"), 1)
        page.size(390, 800)
        self.assertLessEqual(page.eval("document.documentElement.scrollWidth"), 390)
        page.eval("document.getElementById('chip-all').click()")
        self.assertIn("20%", page.eval("document.querySelector('.sum').textContent"))
        # The page is not reloaded. It picks up the change by itself.
        page.eval("window.same = true")
        self.run_tool("update", "--done", "2", "--needs", "3", "Which address?")
        for _ in range(200):
            if page.eval("document.querySelector('.sum').textContent.includes('40%')"):
                break
            time.sleep(.1)
        self.assertEqual(page.eval(sections), "needs,todo,later,done")
        self.assertTrue(page.eval("window.same"))
        self.assertFalse(page.errors)


if __name__ == "__main__":
    unittest.main()
