"""A-Lotta and WTF pages from real processes, over HTTP and in a browser if there is one. Python 3.9+."""

from http.client import HTTPConnection
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from urllib.parse import urlsplit
import warnings

ROOT = Path(__file__).resolve().parents[1]
QUESTIONS = Path(os.environ.get("TEST_PAGES_PLUGIN", ROOT / "plugins/a-lotta"))
DECISIONS = Path(os.environ.get("TEST_PAGES_PLUGIN", ROOT / "plugins/wtf"))
sys.path.insert(0, str(ROOT / "plugins/arch-linux/presentation-pipeline/tools"))
import browser
sys.path.pop(0)

PAIR = [{"label": "Yes <b>", "recommended": True}, {"label": "Nö"}]


def questions(count, prefix="q"):
    return {"title": "Shop", "questions": [
        {"id": f"{prefix}{n}", "question": f"Question {n}? </script>", "options": PAIR} for n in range(1, count + 1)]}


def decisions(count):
    items = [{"id": str(n), "title": f"Rule {n}", "text": "It holds.", "sources": [f"AGENTS.md:{n}"]}
             for n in range(1, count + 1)]
    items[-1]["options"] = PAIR
    return {"title": "Rules", "sections": [{"title": "Work", "items": items}]}


class Case(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="pages é ", ignore_cleanup_errors=True) \
            if sys.version_info >= (3, 10) else tempfile.TemporaryDirectory(prefix="pages é ")
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name).resolve()
        self.env = dict(os.environ, AI_PLUGINS_STATE=str(self.base / "state"))
        self.tool = QUESTIONS / "tools/page.py"

    def command(self, *args):
        return [sys.executable, "-B", str(self.tool), *args]

    def run_tool(self, *args, fail=None):
        result = subprocess.run(self.command(*args), env=self.env, cwd=self.base, capture_output=True, timeout=40)
        error = result.stderr.decode(errors="replace")
        if fail is not None:
            self.assertNotEqual(result.returncode, 0)
            self.assertIn(fail, error)
            self.assertNotIn("Traceback", error)
            return
        self.assertEqual(result.returncode, 0, error)
        return json.loads(result.stdout)

    def open(self, data, *args):
        file = self.base / "input.json"
        file.write_text(json.dumps(data), encoding="utf-8")
        page = self.run_tool("open", str(file), "--no-browser", *args)
        if "id" in page:
            self.addCleanup(subprocess.run, self.command("close", page["id"], "--discard"), env=self.env,
                            cwd=self.base, capture_output=True, timeout=40)
        return page

    def http(self, page, name="", body=None, **headers):
        url = urlsplit(page["url"])
        link = HTTPConnection(url.hostname, url.port, timeout=10)
        self.addCleanup(link.close)
        if body is not None:
            headers.setdefault("Content-Type", "application/json")
        path = headers.pop("path", url.path + name)
        link.request("GET" if body is None else "POST", path, body and json.dumps(body), headers)
        answer = link.getresponse()
        return answer.status, answer.read().decode()

    def stopped(self, page):
        for _ in range(200):
            try:
                self.http(page)
            except OSError:
                return
            time.sleep(.1)
        self.fail("The server is still running.")

    def send(self, page, *ids):
        answers = [{"id": i, "question": "?", "choice": "Nö", "comment": ""} for i in ids]
        self.assertEqual(self.http(page, "send", {"ids": ids, "result": {"answers": answers}})[0], 200)


@unittest.skipUnless((QUESTIONS / "templates/questions.html").is_file(), "Another plugin is under test")
class Questions(Case):
    def test_answers_arrive_in_parts_while_the_page_stays(self):
        page = self.open(questions(23))
        self.assertEqual((page["open"], page["batches"], page["opened"]), (23, 3, False))
        self.assertEqual(self.run_tool("answers", page["id"])["answers"], [])
        wait = subprocess.Popen(self.command("answers", page["id"], "--wait"), env=self.env, stdout=subprocess.PIPE)
        self.addCleanup(wait.stdout.close)
        time.sleep(1.5)
        self.assertIsNone(wait.poll())
        self.send(page, "q1", "q2")
        self.http(page, "dismiss", {"ids": ["q3", "q4", "unknown"]})
        self.http(page, "reopen", {"ids": ["q4"]})
        got = json.loads(wait.communicate(timeout=15)[0])
        self.assertEqual([a["id"] for a in got["answers"]], ["q1", "q2"])
        self.assertEqual(got["answers"][0]["choice"], "Nö")
        rest = self.run_tool("answers", page["id"])
        self.assertEqual(rest["answers"], [])
        # The dismissals can land just before or just after the background command returns.
        self.assertIn("q3", got["dismissed"] + rest["dismissed"])
        self.assertNotIn("q4", rest["dismissed"])
        self.assertEqual(len(rest["open"]), 20)
        self.assertEqual(len(self.run_tool("answers", page["id"], "--all")["answers"]), 2)

    def test_add_withdraw_list_and_close(self):
        page = self.open(questions(2))
        file = self.base / "input.json"
        self.run_tool("open", str(file), "--to", page["id"], "--no-browser", fail="already in use")
        more = self.open(questions(9, "new"), "--to", page["id"])
        self.assertEqual((more["url"], more["open"], more["batches"]), (page["url"], 11, 2))
        self.assertEqual(len(self.run_tool("withdraw", page["id"], "q1", "new1")["open"]), 9)
        self.run_tool("withdraw", page["id"], "q1", fail="Not on this page")
        self.send(page, "q2")
        row, = self.run_tool("list")
        self.assertEqual((row["id"], row["open"], row["unread"], row["page"]), (page["id"], 8, 1, "running"))
        self.run_tool("close", page["id"], fail="nobody has read")
        self.run_tool("answers", page["id"])
        self.run_tool("close", page["id"])
        self.assertEqual(self.run_tool("list"), [])
        self.stopped(page)
        self.run_tool("answers", page["id"], fail="no open page")
        self.run_tool("close", "../..", fail="no open page")

    def test_only_the_page_itself_gets_in(self):
        page = self.open(questions(1))
        good = {"ids": ["q1"], "result": {"answers": []}}
        path = urlsplit(page["url"]).path
        self.assertEqual(self.http(page, path="/")[0], 404)
        self.assertEqual(self.http(page, path="/" + "x" * (len(path) - 2) + "/")[0], 404)
        self.assertEqual(self.http(page, Host="example.com")[0], 404)
        self.assertEqual(self.http(page, "send", good, Host="example.com")[0], 404)
        self.assertEqual(self.http(page, "send", good, **{"Content-Type": "text/plain"})[0], 400)
        self.assertEqual(self.http(page, "send", ["wrong"])[0], 400)
        self.assertEqual(self.http(page, "theme", {"theme": "../x"})[0], 400)
        self.assertEqual(self.run_tool("answers", page["id"])["open"], ["q1"])
        status, html = self.http(page)
        self.assertEqual(status, 200)
        self.assertEqual(html.count("</script>"), 2)

    def test_restart_keeps_the_address_and_the_answers(self):
        page = self.open(questions(2))
        self.send(page, "q1")
        folder = self.base / "state/questions" / page["id"]
        hidden = folder / "hidden"
        (folder / "data.json").rename(hidden)
        self.stopped(page)
        hidden.rename(folder / "data.json")
        got = self.run_tool("answers", page["id"], "--wait")
        self.assertEqual((len(got["answers"]), got["page"]), (1, "stopped"))
        again = self.run_tool("open", "--to", page["id"], "--no-browser")
        self.assertEqual((again["url"], again["open"]), (page["url"], 1))

    def test_unusable_files(self):
        broken = {"no options": lambda d: d["questions"][0].pop("options"), "same id": lambda d: d["questions"][1].update(id="q1"),
                  "no title text": lambda d: d.update(title=7), "no list": lambda d: d.update(questions={})}
        for name, change in broken.items():
            data = questions(2)
            change(data)
            file = self.base / "bad.json"
            file.write_text(json.dumps(data), encoding="utf-8")
            with self.subTest(name):
                self.run_tool("open", str(file), "--no-browser", fail="")
        self.run_tool("open", str(self.base / "missing.json"), fail="Could not read")

    @unittest.skipUnless(sys.platform.startswith("linux"), "Uses a stand-in for xdg-open")
    def test_opens_the_browser_and_knows_that_it_did(self):
        programs = self.base / "bin"
        programs.mkdir()
        fake = programs / "xdg-open"
        fake.write_text(f"#!{sys.executable}\nimport sys, time, urllib.request\n"
                        "urllib.request.urlopen(sys.argv[1]).read()\ntime.sleep(35)\n")
        fake.chmod(0o755)
        self.env.update(PATH=str(programs), DISPLAY=":fake", no_proxy="*")
        file = self.base / "input.json"
        file.write_text(json.dumps(questions(1)))
        begin = time.monotonic()
        page = self.run_tool("open", str(file))
        self.addCleanup(self.run_tool, "close", page["id"], "--discard")
        self.assertTrue(page["opened"])
        # The browser stays open. The command does not wait for it.
        self.assertLess(time.monotonic() - begin, 30)


class Both(Case):
    @unittest.skipIf(os.name == "nt", "Runs the hook command in a POSIX shell")
    def test_a_line_in_the_chat_when_a_page_opens_and_when_answers_come_in(self):
        both = ((QUESTIONS, "questions", questions(2), ["q1"], {"answers": [{"id": "q1", "choice": "Yes"}]},
                 "A-Lotta: 2 questions open", "A-Lotta: 1 answer in, 1 question open"),
                (DECISIONS, "decisions", decisions(12), ["1", "12"], {"changes": []},
                 "WTF: 12 decisions to check, 1 conflict", "WTF: 1 review in, 10 decisions to check"))
        for plugin, kind, data, ids, result, first, second in both:
            if not (plugin / f"templates/{kind}.html").is_file():
                continue
            with self.subTest(plugin.name):
                self.tool = plugin / "tools/page.py"
                page = self.open(data)
                self.assertEqual(page["line"], f"{first} · {page['url']}")
                printed = json.dumps(page, ensure_ascii=False, indent=1)
                for file, root in (("hooks.json", "CLAUDE_PLUGIN_ROOT"), ("codex.json", "PLUGIN_ROOT")):
                    rule = json.loads((plugin / "hooks" / file).read_bytes())["hooks"]["PostToolUse"][0]["hooks"][0]
                    for command, said in (("python3 page.py open x", {"systemMessage": page["line"]}), ("cat x", None)):
                        event = dict(hook_event_name="PostToolUse", tool_input={"command": command}, tool_response={"stdout": printed})
                        done = subprocess.run(["sh", "-c", rule["command"]], env=dict(self.env, **{root: str(plugin)}),
                                              input=json.dumps(event).encode(), capture_output=True, timeout=40)
                        self.assertEqual((done.returncode, done.stderr), (0, b""))
                        self.assertEqual(json.loads(done.stdout) if done.stdout else None, said)
                self.assertNotIn("line", self.run_tool("answers", page["id"]))
                self.assertEqual(self.http(page, "send", {"ids": ids, "result": result})[0], 200)
                self.assertEqual(self.run_tool("answers", page["id"])["line"], f"{second} · {page['url']}")

    def test_own_example_opens_and_the_copy_page_needs_no_server(self):
        for plugin in {QUESTIONS, DECISIONS}:
            self.tool = plugin / "tools/page.py"
            with self.subTest(plugin=plugin.name):
                data = self.run_tool("example")
                self.assertGreater(self.open(data)["open"], 1)
                copy = Path(self.open(data, "--copy")["page"])
                self.addCleanup(shutil.rmtree, copy.parent)
                self.assertNotIn('"host"', copy.read_text(encoding="utf-8"))

    @unittest.skipIf("TEST_PAGES_PLUGIN" in os.environ, "Compares the source folders")
    def test_both_plugins_ship_the_same_tool(self):
        self.assertEqual((QUESTIONS / "tools/page.py").read_bytes(), (DECISIONS / "tools/page.py").read_bytes())
        shared = {(ROOT / "plugins" / p / "tools/localpage.py").read_bytes() for p in ("a-lotta", "wtf", "state")}
        self.assertEqual(len(shared), 1)


@unittest.skipUnless((DECISIONS / "templates/decisions.html").is_file(), "Another plugin is under test")
class Decisions(Case):
    def setUp(self):
        super().setUp()
        self.tool = DECISIONS / "tools/page.py"

    def test_conflicts_move_to_the_top(self):
        page = self.open(decisions(12))
        self.assertEqual((page["open"], page["batches"]), (12, 2))
        first = json.loads((self.base / "state/decisions" / page["id"] / "data.json").read_text(encoding="utf-8"))["sections"][0]
        self.assertEqual((first["title"], [i["id"] for i in first["items"]]), ("Conflicts", ["12"]))


@unittest.skipUnless(browser.find(), "No Chromium-family browser")
class InTheBrowser(Case):
    def visit(self, data):
        warnings.simplefilter("ignore", ResourceWarning)
        opened = self.open(data)
        chrome = browser.Browser(size=(900, 1000))
        self.addCleanup(chrome.close)
        page = chrome.page(size=(900, 1000))
        page.goto(opened["url"])
        return opened, page

    def until(self, page, test):
        for _ in range(300):
            if page.eval(test):
                return
            time.sleep(.05)
        self.fail(f"{test} never became true. {page.errors}")

    def shot(self, page, name):
        if os.environ.get("TEST_PAGES_SHOTS"):
            page.shot(str(Path(os.environ["TEST_PAGES_SHOTS"]) / name))

    @unittest.skipUnless((QUESTIONS / "templates/questions.html").is_file(), "Another plugin is under test")
    def test_question_batches(self):
        opened, page = self.visit(questions(12))
        self.assertEqual(page.eval("document.querySelectorAll('.q').length"), 10)
        self.assertEqual(page.eval("document.querySelector('.batch span').textContent"), "Batch 1 of 2")
        self.shot(page, "questions.jpg")
        page.eval("document.getElementById('o-q1-1').click(); document.getElementById('send').click()")
        self.until(page, "document.querySelectorAll('.q').length === 9")
        got = self.run_tool("answers", opened["id"])
        self.assertEqual((got["answers"][0]["choice"], len(got["open"])), ("Nö", 11))
        page.eval("for (let n = 2; n <= 10; n++) document.getElementById(`o-q${n}-0`).click(); document.getElementById('send').click()")
        self.until(page, "document.querySelector('.batch span')?.textContent === 'Batch 2 of 2'")
        self.assertEqual(page.eval("document.querySelectorAll('.q').length"), 2)
        page.eval("document.getElementById('d-q11').click(); document.getElementById('undo').click()")
        # What was answered in the chat disappears when the user comes back.
        self.run_tool("withdraw", opened["id"], "q12")
        page.eval("document.dispatchEvent(new Event('visibilitychange'))")
        self.until(page, "document.readyState === 'complete' && document.querySelectorAll('.q').length === 1")
        self.assertEqual(self.run_tool("answers", opened["id"])["open"], ["q11"])
        self.assertFalse(page.errors)

    @unittest.skipUnless((QUESTIONS / "templates/questions.html").is_file(), "Another plugin is under test")
    def test_light_and_dark_are_remembered_for_the_next_page(self):
        opened, page = self.visit(questions(1))
        color = "getComputedStyle(document.body).backgroundColor"
        before = page.eval(color)
        page.eval("document.getElementById('theme').click()")
        after = page.eval(color)
        self.assertNotEqual(before, after)
        self.assertEqual({before, after}, {"rgb(251, 243, 244)", "rgb(23, 18, 19)"})
        file = self.base / "state/theme.json"
        for _ in range(40):
            if file.exists():
                break
            time.sleep(.05)
        _, other = self.visit(questions(1))
        self.assertEqual(other.eval(color), after)

    @unittest.skipUnless((DECISIONS / "templates/decisions.html").is_file(), "Another plugin is under test")
    def test_decision_batches_speak_only_for_themselves(self):
        self.tool = DECISIONS / "tools/page.py"
        opened, page = self.visit(decisions(12))
        self.assertEqual(page.eval("document.querySelectorAll('.d').length"), 10)
        self.assertEqual(page.eval("document.querySelector('.d').dataset.id"), "12")
        self.shot(page, "decisions.jpg")
        page.eval("document.querySelector('[data-id=\"1\"] .acts button:last-child').click(); document.getElementById('send').click()")
        self.until(page, "document.querySelector('.batch').textContent === 'Batch 2 of 2'")
        got = self.run_tool("answers", opened["id"])
        review, = got["reviews"]
        self.assertEqual((review["undecided"], len(review["covers"]), got["open"]), (["12"], 10, ["10", "11"]))
        self.assertEqual([(c["id"], c["action"]) for c in review["changes"]], [("1", "remove")])
        page.eval("document.getElementById('back').click(); document.querySelector('.opt').click(); document.getElementById('send').click()")
        self.until(page, "document.querySelector('.batch').textContent === 'Batch 2 of 2'")
        review, = self.run_tool("answers", opened["id"])["reviews"]
        self.assertEqual((review["undecided"], review["changes"][0]["choice"]), ([], "Yes <b>"))
        page.eval("document.getElementById('send').click()")
        self.until(page, "document.querySelector('.said').textContent.includes('close this page')")
        self.assertEqual(self.run_tool("answers", opened["id"])["open"], [])
        self.assertFalse(page.errors)


if __name__ == "__main__":
    unittest.main()
