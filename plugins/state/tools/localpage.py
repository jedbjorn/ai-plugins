"""A page on this computer only: its files, its small server and the browser. Shared by three plugins."""

import hmac
from http.client import HTTPConnection, HTTPException
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import re
import secrets
import shutil
from socketserver import TCPServer
import subprocess
import sys
import tempfile
import threading
import time

TEMPLATE = next((Path(__file__).resolve().parents[1] / "templates").glob("*.html"))
KIND = TEMPLATE.stem
NAME = {"questions": "A-Lotta", "decisions": "WTF", "state": "State"}[KIND]
# Read once: an update can remove this folder while a page is still open.
PAGE = TEMPLATE.read_text(encoding="utf-8")
BLOCK = re.compile(r'(<script type="application/json" id="data">\n).*?(\n</script>)', re.S)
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


def render(data):
    raw = json.dumps(data, ensure_ascii=False, indent=1).replace("<", "\\u003c")
    page, count = BLOCK.subn(lambda m: m[1] + raw + m[2], PAGE)
    if count != 1:
        raise Problem("The page template is damaged.")
    return page


def example():
    return json.loads(BLOCK.search(PAGE)[0].split("\n", 1)[1].rsplit("\n", 1)[0])


def serve(path, view, receive):
    """Serve one folder. view gives the page its content and receive stores what the page sends."""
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
            if name not in ("", "data"):
                return self.reply(404)
            shown = dict(view(path, data), id=path.name, host=version, theme=read(look()))
            if name == "data":
                return self.reply(200, json.dumps(shown, ensure_ascii=False), "application/json")
            self.reply(200, render(shown), "text/html")
            (path / "seen").touch()

        def do_POST(self):
            name = self.path[len(base):]
            size = self.headers.get("Content-Length", "")
            if not self.allowed():
                return self.reply(404)
            # Another site cannot send JSON here without asking first, and gets no permission.
            if self.headers.get("Content-Type") != "application/json" or not size.isdecimal() or int(size) > LIMIT:
                return self.reply(400)
            try:
                body = json.loads(self.rfile.read(int(size)))
                if name == "theme":
                    write(look(), {"light": "light", "dark": "dark"}[body["theme"]])
                    return self.reply(200)
                with lock:
                    receive(path, name, body)
            except (ValueError, KeyError, TypeError):
                return self.reply(400)
            last[0] = time.monotonic()
            self.reply(200)

    class Server(ThreadingHTTPServer):
        daemon_threads = True
        # Two pages must never share a port. On Windows this option would let them.
        allow_reuse_address = os.name != "nt"

        def server_bind(self):
            # HTTPServer also asks the network for this computer's name, which can take longer than a start may.
            TCPServer.server_bind(self)
            self.server_name, self.server_port = self.server_address[:2]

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


def start(path, seconds=10):
    url = running(path)
    if url:
        return url
    command = [sys.executable, "-B", os.path.abspath(sys.argv[0]), "_serve", path.name]
    quiet = dict(stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, cwd=Path.home())
    if os.name == "nt":
        detached = subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP
        try:
            subprocess.Popen(command, creationflags=detached | subprocess.CREATE_BREAKAWAY_FROM_JOB, **quiet)
        except OSError:
            subprocess.Popen(command, creationflags=detached, **quiet)
    else:
        subprocess.Popen(command, start_new_session=True, **quiet)
    for _ in range(seconds * 10):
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


def show(path, browser=True):
    """Start the page and open it. Only the page itself can prove that a browser showed it."""
    (path / "seen").unlink(missing_ok=True)
    url = start(path)
    for _ in range(100 if browser and browse(url) else 0):
        if (path / "seen").exists():
            break
        time.sleep(.1)
    return dict(url=url, opened=(path / "seen").exists())


def line(url, *parts):
    """One line for the user. The hook puts it in the chat, so the agent has nothing to do."""
    return f"{NAME}: {', '.join(p for p in parts if p)}" + (f" · {url}" if url else "")


def count(number, word):
    return f"{number} {word}{'' if number == 1 else 's'}"


def ran(event):
    """The shell command of a hook event and what it printed."""
    command = (event.get("tool_input") or {}).get("command")
    result = event.get("tool_response")
    printed = "\n".join(map(str, result.values())) if isinstance(result, dict) else str(result or "")
    return " ".join(map(str, command)) if isinstance(command, list) else str(command or ""), printed


def news(event):
    """The last line this plugin printed in a command."""
    command, printed = ran(event)
    if event.get("hook_event_name") != "PostToolUse" or Path(sys.argv[0]).name not in command:
        return None
    found = re.findall(rf'"line": ("{NAME}: (?:[^"\\]|\\.)*")', printed)
    return "".join(c for c in json.loads(found[-1]) if c.isprintable()) if found else None


def answer_hook(*makers):
    """Never disturb the work: no output and no error unless there is something to say."""
    try:
        event, out = json.loads(sys.stdin.buffer.read()), {}
        for maker in makers:
            out.update(maker(event) or {})
        if out:
            print(json.dumps(out))
    except Exception:
        pass


def tell(event):
    text = news(event)
    return text and {"systemMessage": text}


def snapshot(data, browser=True):
    """The same page as a plain file, for places where no local server can run."""
    target = Path(tempfile.mkdtemp(prefix=f"{KIND}-")) / f"{KIND}.html"
    target.write_text(render(dict(data, theme=read(look()))), encoding="utf-8")
    started = browser and browse(target.as_uri())
    return dict(page=str(target), browser="started, not confirmed" if started else "not opened")


def create(path, data):
    path.mkdir(parents=True, mode=0o700, exist_ok=True)
    write(path / "session.json", dict(token=secrets.token_urlsafe(24)))
    write(path / "data.json", data)


def delete(path):
    # The server stops by itself once its data is gone.
    (path / "data.json").unlink()
    shutil.rmtree(path)
