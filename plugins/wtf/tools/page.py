"""Open a page of questions or decisions in the browser and collect what the user sends back.

The page is served on this computer only. Every command prints JSON. Python 3.9+, no packages.
"""

import argparse
import hmac
from http.client import HTTPConnection, HTTPException
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import subprocess
import sys
import tempfile
import threading
import time

TEMPLATE = next((Path(__file__).resolve().parents[1] / "templates").glob("*.html"))
KIND = TEMPLATE.stem
BLOCK = re.compile(r'(<script type="application/json" id="data">\n).*?(\n</script>)', re.S)
BATCH = 10
IDLE = 72 * 3600
LIMIT = 1_000_000


class Problem(Exception):
    pass


def store():
    """Outside the project, and still there after a restart."""
    if os.environ.get("AI_PLUGINS_STATE"):
        base = Path(os.environ["AI_PLUGINS_STATE"])
    elif sys.platform == "win32":
        base = Path(os.environ.get("LOCALAPPDATA") or Path.home() / "AppData/Local") / "ai-plugins"
    elif sys.platform == "darwin":
        base = Path.home() / "Library/Application Support/ai-plugins"
    else:
        base = Path(os.environ.get("XDG_STATE_HOME") or Path.home() / ".local/state") / "ai-plugins"
    return base.absolute() / KIND


def look():
    """Light or dark, once the user has picked. Every later page starts with it."""
    return store().parent / "theme.json"


def folder(ident):
    path = store() / ident
    if not re.fullmatch(r"[0-9a-z-]{1,60}", ident) or not (path / "data.json").is_file():
        raise Problem(f"There is no open page called {ident}. Use list to see them.")
    return path


def read(path, default=None):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return default


def write(path, value):
    fd, temp = tempfile.mkstemp(dir=path.parent, prefix=".new-")
    with os.fdopen(fd, "w", encoding="utf-8") as file:
        json.dump(value, file, ensure_ascii=False, indent=1)
    for attempt in range(20):
        try:
            return os.replace(temp, path)
        except PermissionError:  # Windows, while the page is being read.
            if attempt == 19:
                raise
            time.sleep(.05)


def text(value, where, required=True):
    if value is None and not required:
        return
    if not isinstance(value, str) or (required and not value.strip()):
        raise Problem(f"{where} needs text.")


def options(item, where):
    choices = item.get("options")
    if not isinstance(choices, list) or len(choices) < 2:
        raise Problem(f"{where} needs at least two options.")
    for choice in choices:
        if not isinstance(choice, dict):
            raise Problem(f"{where} has an option that is not an object.")
        text(choice.get("label"), f"An option of {where}")
        text(choice.get("why"), f"An option of {where}", False)
    if sum(bool(c.get("recommended")) for c in choices) > 1:
        raise Problem(f"{where} recommends more than one option.")


def items(data):
    if KIND == "questions":
        return data["questions"]
    return [item for section in data["sections"] for item in section["items"]]


def check(data):
    """Refuse what the page cannot show. Conflicts always come first."""
    if not isinstance(data, dict):
        raise Problem("The file needs one JSON object.")
    text(data.get("title"), "The title", False)
    data.setdefault("title", KIND.capitalize())
    key = "questions" if KIND == "questions" else "sections"
    if not isinstance(data.get(key), list) or not all(isinstance(x, dict) for x in data[key]):
        raise Problem(f"The file needs a list called {key}.")
    if KIND == "decisions":
        for section in data["sections"]:
            text(section.get("title"), "Every section title")
            if not isinstance(section.get("items"), list) or not all(isinstance(x, dict) for x in section["items"]):
                raise Problem(f"The section {section['title']} needs a list called items.")
    seen = set()
    for item in items(data):
        ident = item.get("id")
        if not isinstance(ident, str) or not re.fullmatch(r"[\w.-]{1,60}", ident) or ident in seen:
            raise Problem(f"Every id must be unique, with letters, digits, dots or dashes: {ident!r}.")
        seen.add(ident)
        if KIND == "questions":
            text(item.get("question"), f"Question {ident}")
            text(item.get("about"), f"The background of {ident}", False)
            options(item, ident)
        else:
            text(item.get("title"), f"Decision {ident}")
            text(item.get("text"), f"Decision {ident}")
            for name in ("quotes", "details", "sources"):
                if not isinstance(item.get(name, []), list):
                    raise Problem(f"{name} of {ident} needs a list.")
            for quote in item.get("quotes", []):
                text(isinstance(quote, dict) and quote.get("text") or None, f"A quote of {ident}")
            if "options" in item:
                options(item, ident)
    if not seen:
        raise Problem("There is nothing to show.")
    if KIND == "decisions":
        conflicts = [i for i in items(data) if "options" in i]
        rest = [dict(s, items=[i for i in s["items"] if "options" not in i]) for s in data["sections"]]
        first = [{"title": "Conflicts", "items": conflicts}] if conflicts else []
        data["sections"] = first + [s for s in rest if s["items"]]
    data.pop("host", None)
    return data


def events(path):
    try:
        lines = (path / "answers.jsonl").read_text(encoding="utf-8").split("\n")[:-1]
    except FileNotFoundError:
        return []
    return [json.loads(line) for line in lines]


def gone(log):
    """What the user has dealt with, by id."""
    state = {}
    for event in log:
        for ident in event["ids"]:
            if event["type"] == "reopen":
                state.pop(ident, None)
            else:
                state[ident] = "dismissed" if event["type"] == "dismiss" else "answered"
    return state


def still_open(data, log):
    done = gone(log)
    return [i["id"] for i in items(data) if i["id"] not in done]


def render(data):
    raw = json.dumps(data, ensure_ascii=False, indent=1).replace("<", "\\u003c")
    page, count = BLOCK.subn(lambda m: m[1] + raw + m[2], TEMPLATE.read_text(encoding="utf-8"))
    if count != 1:
        raise Problem("The page template is damaged.")
    return page


def serve(path):
    session = read(path / "session.json")
    base = f"/{session['token']}/"
    lock = threading.Lock()
    last = [time.monotonic()]

    class Handler(BaseHTTPRequestHandler):
        timeout = 20

        def log_message(self, *args):
            pass

        def reply(self, status, body="", kind="text/plain"):
            raw = body.encode()
            self.send_response(status)
            for name, value in (("Content-Type", kind + "; charset=utf-8"), ("Content-Length", str(len(raw))),
                                ("Cache-Control", "no-store"), ("Referrer-Policy", "no-referrer"),
                                ("X-Content-Type-Options", "nosniff"), ("X-Frame-Options", "DENY")):
                self.send_header(name, value)
            self.end_headers()
            self.wfile.write(raw)

        def allowed(self):
            # The Host check stops another site from reaching this page through its own name.
            host = self.headers.get("Host") == f"127.0.0.1:{self.server.server_port}"
            return host and hmac.compare_digest(self.path[:len(base)].encode(), base.encode())

        def do_GET(self):
            data = read(path / "data.json")
            if not self.allowed() or data is None:
                return self.reply(404)
            name = self.path[len(base):]
            if name == "ping":
                return self.reply(200, path.name)
            last[0] = time.monotonic()
            version = str((path / "data.json").stat().st_mtime_ns)
            if name == "version":
                return self.reply(200, version)
            if name:
                return self.reply(404)
            self.reply(200, render(dict(data, id=path.name, host=version, theme=read(look()),
                                         gone=gone(events(path)))), "text/html")
            (path / "seen").touch()

        def do_POST(self):
            name = self.path[len(base):]
            size = self.headers.get("Content-Length", "")
            if not self.allowed() or name not in ("send", "dismiss", "reopen", "theme"):
                return self.reply(404)
            # Another site cannot send JSON here without asking first, and gets no permission.
            if self.headers.get("Content-Type") != "application/json" or not size.isdecimal() or int(size) > LIMIT:
                return self.reply(400)
            try:
                body = json.loads(self.rfile.read(int(size)))
                if name == "theme":
                    write(look(), {"light": "light", "dark": "dark"}[body["theme"]])
                    return self.reply(200)
                known = {i["id"] for i in items(read(path / "data.json"))}
                ids = [i for i in body["ids"] if i in known]
                event = dict(type=name, ids=ids, at=time.strftime("%Y-%m-%dT%H:%M:%S%z"))
                if name == "send":
                    event["result"] = dict(body["result"])
            except (ValueError, KeyError, TypeError):
                return self.reply(400)
            with lock, open(path / "answers.jsonl", "a", encoding="utf-8") as file:
                file.write(json.dumps(event, ensure_ascii=False) + "\n")
            last[0] = time.monotonic()
            self.reply(200)

    class Server(ThreadingHTTPServer):
        daemon_threads = True
        # Two pages must never share a port. On Windows this option would let them.
        allow_reuse_address = os.name != "nt"

        def service_actions(self):
            if time.monotonic() - last[0] > IDLE or not (path / "data.json").exists():
                threading.Thread(target=self.shutdown, daemon=True).start()

    try:
        server = Server(("127.0.0.1", session.get("port", 0)), Handler)
    except OSError:
        server = Server(("127.0.0.1", 0), Handler)
    with server:
        write(path / "session.json", dict(session, port=server.server_port))
        server.serve_forever()


def running(path):
    session = read(path / "session.json", {})
    if not session.get("port"):
        return None
    link = HTTPConnection("127.0.0.1", session["port"], timeout=2)
    try:
        link.request("GET", f"/{session['token']}/ping")
        if link.getresponse().read() == path.name.encode():
            return f"http://127.0.0.1:{session['port']}/{session['token']}/"
    except (OSError, HTTPException):
        pass
    finally:
        link.close()


def start(path):
    url = running(path)
    if url:
        return url
    command = [sys.executable, "-B", os.path.abspath(__file__), "_serve", path.name]
    quiet = dict(stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, cwd=Path.home())
    if os.name == "nt":
        detached = subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP
        try:
            subprocess.Popen(command, creationflags=detached | subprocess.CREATE_BREAKAWAY_FROM_JOB, **quiet)
        except OSError:
            subprocess.Popen(command, creationflags=detached, **quiet)
    else:
        subprocess.Popen(command, start_new_session=True, **quiet)
    for _ in range(100):
        time.sleep(.1)
        url = running(path)
        if url:
            return url
    raise Problem("The page could not start here. Ask to run this outside the sandbox, or use --copy.")


def browse(url):
    """Never let the browser hold this command's output open."""
    if sys.platform == "win32":
        try:
            os.startfile(url)
            return True
        except OSError:
            return False
    names = ["open"] if sys.platform == "darwin" else ["wslview", "xdg-open"]
    program = next(filter(None, map(shutil.which, names)), None)
    screen = sys.platform == "darwin" or os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY")
    if not program or not (screen or program.endswith("wslview")):
        return False
    subprocess.Popen([program, url], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                     stderr=subprocess.DEVNULL, start_new_session=True)
    return True


def open_page(args):
    data = None
    if args.file:
        try:
            data = check(json.loads(Path(args.file).read_text(encoding="utf-8-sig")))
        except (OSError, ValueError) as error:
            raise Problem(f"Could not read {args.file}. {error}")
    elif not args.to:
        raise Problem("Name a JSON file, or an open page with --to.")
    if args.copy:
        if data is None:
            raise Problem("--copy needs a JSON file.")
        ident = secrets.token_hex(4)
        target = Path(tempfile.mkdtemp(prefix=f"{KIND}-")) / f"{KIND}.html"
        target.write_text(render(dict(data, id=ident, theme=read(look()))), encoding="utf-8")
        started = not args.no_browser and browse(target.as_uri())
        return dict(page=str(target), browser="started, not confirmed" if started else "not opened",
                    answers="The user copies them into the chat.")
    if args.to:
        path = folder(args.to)
        if data:
            old = read(path / "data.json")
            if KIND == "decisions":
                raise Problem("Open a new page for a new set of decisions.")
            used = {i["id"] for i in items(old)} | set(gone(events(path)))
            twice = sorted(used & {i["id"] for i in items(data)})
            if twice:
                raise Problem(f"These ids are already in use: {', '.join(twice)}.")
            write(path / "data.json", dict(old, questions=old["questions"] + data["questions"]))
    else:
        path = store() / f"{time.strftime('%m%d')}-{secrets.token_hex(3)}"
        path.mkdir(parents=True, mode=0o700)
        write(path / "session.json", dict(token=secrets.token_urlsafe(24)))
        write(path / "data.json", data)
    (path / "seen").unlink(missing_ok=True)
    url = start(path)
    opened = not args.no_browser and browse(url)
    # Only the page itself can prove that a browser showed it.
    for _ in range(100 if opened else 0):
        if (path / "seen").exists():
            break
        time.sleep(.1)
    left = still_open(read(path / "data.json"), events(path))
    return dict(id=path.name, url=url, opened=(path / "seen").exists(), open=len(left),
                batches=-(-len(left) // BATCH))


def answers(args):
    path = folder(args.id)
    tries = 0
    while True:
        data = read(path / "data.json")
        if data is None:
            return dict(id=args.id, page="closed")
        log = events(path)
        new = log if args.all else log[read(path / "read.json", 0):]
        left = still_open(data, log)
        if not args.wait or not left or any(e["type"] == "send" for e in new):
            break
        # A busy computer can miss one check.
        tries = 0 if running(path) else tries + 1
        if tries > 2:
            break
        time.sleep(1)
    sent = [e["result"] for e in new if e["type"] == "send"]
    done = gone(log)
    out = dict(id=args.id, title=data["title"])
    if KIND == "questions":
        out["answers"] = [a for r in sent for a in r.get("answers", [])]
        touched = {i for e in new if e["type"] == "dismiss" for i in e["ids"]}
        out["dismissed"] = sorted(i for i in touched if done.get(i) == "dismissed")
    else:
        out["reviews"] = sent
    out.update(open=left, page="running" if running(path) else "stopped")
    return out, (path / "read.json", len(log))


def withdraw(args):
    path = folder(args.id)
    data = read(path / "data.json")
    missing = set(args.ids) - {i["id"] for i in items(data)}
    if missing:
        raise Problem(f"Not on this page: {', '.join(sorted(missing))}.")
    if KIND == "questions":
        data["questions"] = [q for q in data["questions"] if q["id"] not in args.ids]
    else:
        data["sections"] = [dict(s, items=[i for i in s["items"] if i["id"] not in args.ids]) for s in data["sections"]]
        data["sections"] = [s for s in data["sections"] if s["items"]]
    write(path / "data.json", data)
    return dict(id=args.id, open=still_open(data, events(path)))


def pages(args):
    rows = []
    for file in sorted(store().glob("*/data.json")):
        path, data = file.parent, read(file)
        log = events(path)
        rows.append(dict(id=path.name, title=data["title"], open=len(still_open(data, log)),
                         unread=len(log) - read(path / "read.json", 0), page="running" if running(path) else "stopped"))
    return rows


def example(args):
    return json.loads(BLOCK.search(TEMPLATE.read_text(encoding="utf-8"))[0].split("\n", 1)[1].rsplit("\n", 1)[0])


def close(args):
    path = folder(args.id)
    unread = len(events(path)) - read(path / "read.json", 0)
    if unread and not args.discard:
        raise Problem("There are answers here that nobody has read. Read them first.")
    # The server stops by itself once its data is gone.
    (path / "data.json").unlink()
    shutil.rmtree(path)
    return dict(id=args.id, page="closed")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("example", help="Print a small file in the right format")
    one = commands.add_parser("open", help="Show a JSON file in the browser, or open a page again")
    one.add_argument("file", nargs="?")
    one.add_argument("--to", metavar="ID", help="Add to this page, or open it again")
    one.add_argument("--copy", action="store_true", help="No local server. The user copies the answers into the chat")
    one.add_argument("--no-browser", action="store_true")
    one = commands.add_parser("answers", help="What the user sent since the last time")
    one.add_argument("id")
    one.add_argument("--wait", action="store_true", help="Return when something was sent. Run it in the background")
    one.add_argument("--all", action="store_true", help="Everything so far, also what was read before")
    one = commands.add_parser("withdraw", help="Take items off the page")
    one.add_argument("id")
    one.add_argument("ids", nargs="+")
    commands.add_parser("list", help="All pages on this computer")
    one = commands.add_parser("close", help="Stop the page and delete its content and answers")
    one.add_argument("id")
    one.add_argument("--discard", action="store_true", help="Also when there are unread answers")
    if sys.argv[1:2] == ["_serve"]:
        return serve(folder(sys.argv[2]))
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    run = dict(example=example, open=open_page, answers=answers, withdraw=withdraw, list=pages, close=close)[args.command]
    try:
        result = run(args)
        after = None
        if isinstance(result, tuple):
            result, after = result
        print(json.dumps(result, ensure_ascii=False, indent=1), flush=True)
        if after:
            write(*after)
    except (Problem, OSError) as error:
        sys.exit(str(error))


if __name__ == "__main__":
    main()
