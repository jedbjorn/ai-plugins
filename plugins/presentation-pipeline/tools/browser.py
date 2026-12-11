"""Drives a Chromium-family browser (Chrome, Edge, Chromium, Brave) that is already on the machine, headless,
through its DevTools protocol. Standard library only: no Playwright, no Node, nothing to install.

    with browser.Browser() as b:
        page = b.page(size=(1920, 1080))
        page.goto("file:///.../dist/index.html")
        page.eval("Deck.go(2, 1)")              # any JavaScript; promises are awaited; the value comes back
        page.shot("slide.jpg")
        page.errors, page.requests, page.failed  # what the page threw, asked for and could not load

DECK_BROWSER names the program when it is somewhere unusual. Only the first found is used:
chromium, chrome, edge, brave on the PATH, then the usual install folders on macOS and Windows.
"""
import base64
import collections
import json
import os
import shutil
import socket
import struct
import subprocess
import sys
import tempfile
import time

NAMES = ("chromium", "chromium-browser", "google-chrome", "google-chrome-stable", "chrome", "microsoft-edge",
         "microsoft-edge-stable", "msedge", "brave-browser", "brave")
KEYS = {"ArrowLeft": 37, "ArrowUp": 38, "ArrowRight": 39, "ArrowDown": 40, "PageUp": 33, "PageDown": 34, "End": 35,
        "Home": 36, " ": 32, "Enter": 13, "Escape": 27, "Tab": 9}


def find():
    """The path of a browser that can be driven, or None."""
    named = os.environ.get("DECK_BROWSER")
    if named:
        return named if os.path.exists(named) else shutil.which(named)
    for name in NAMES:
        found = shutil.which(name)
        if found:
            return found
    places = []
    if sys.platform == "darwin":
        places = [f"/Applications/{app}.app/Contents/MacOS/{app}" for app in
                  ("Google Chrome", "Microsoft Edge", "Chromium", "Brave Browser")]
    elif os.name == "nt":
        roots = [os.environ.get(key) for key in ("PROGRAMFILES", "PROGRAMFILES(X86)", "LOCALAPPDATA")]
        places = [os.path.join(root, *tail) for root in roots if root for tail in (
            ("Google", "Chrome", "Application", "chrome.exe"), ("Microsoft", "Edge", "Application", "msedge.exe"),
            ("BraveSoftware", "Brave-Browser", "Application", "brave.exe"), ("Chromium", "Application", "chrome.exe"))]
    return next((place for place in places if os.path.exists(place)), None)


def file_url(path):
    path = os.path.abspath(path).replace(os.sep, "/")
    from urllib.parse import quote
    return "file://" + ("" if path.startswith("/") else "/") + quote(path, safe="/:")


class Socket:
    """Just enough of the WebSocket protocol to talk to a browser on this machine."""

    def __init__(self, url):
        host, _, rest = url[len("ws://"):].partition("/")
        name, _, port = host.partition(":")
        self.sock = socket.create_connection((name, int(port)), timeout=30)
        key = base64.b64encode(os.urandom(16)).decode()
        self.sock.sendall((f"GET /{rest} HTTP/1.1\r\nHost: {host}\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n"
                           f"Sec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\n\r\n").encode())
        self.buffer = b""
        head = b""
        while b"\r\n\r\n" not in head:
            chunk = self.sock.recv(4096)
            if not chunk:
                raise ConnectionError("the browser closed the connection during the handshake")
            head += chunk
        head, _, self.buffer = head.partition(b"\r\n\r\n")
        if b" 101 " not in head.split(b"\r\n")[0]:
            raise ConnectionError("the browser refused the connection: " + head.split(b"\r\n")[0].decode("latin-1"))

    def send(self, text, opcode=1):
        data = text.encode() if isinstance(text, str) else text
        mask = os.urandom(4)
        size = len(data)
        head = bytes([0x80 | opcode]) + (bytes([0x80 | size]) if size < 126 else bytes([0x80 | 126]) + struct.pack(">H", size)
                                         if size < 65536 else bytes([0x80 | 127]) + struct.pack(">Q", size))
        body = bytes(b ^ mask[i % 4] for i, b in enumerate(data)) if size < 4096 else (
            int.from_bytes(data, "big") ^ int.from_bytes((mask * (size // 4 + 1))[:size], "big")).to_bytes(size, "big")
        self.sock.sendall(head + mask + body)

    def read(self, count, deadline):
        while len(self.buffer) < count:
            left = deadline - time.monotonic()
            if left <= 0:
                raise TimeoutError
            self.sock.settimeout(left)
            try:
                chunk = self.sock.recv(1 << 20)
            except socket.timeout:
                raise TimeoutError from None
            if not chunk:
                raise ConnectionError("the browser closed the connection")
            self.buffer += chunk
        data, self.buffer = self.buffer[:count], self.buffer[count:]
        return data

    def receive(self, deadline):
        """One whole text message, or TimeoutError once the deadline passes with none started."""
        message = b""
        while True:
            # Only the wait for a message's first bytes may time out; once it has begun, finish it.
            first = self.read(2, deadline if not message else time.monotonic() + 30)
            final, opcode, size = first[0] & 0x80, first[0] & 0x0F, first[1] & 0x7F
            late = time.monotonic() + 30
            if size == 126:
                size = struct.unpack(">H", self.read(2, late))[0]
            elif size == 127:
                size = struct.unpack(">Q", self.read(8, late))[0]
            payload = self.read(size, time.monotonic() + 60)
            if opcode == 8:
                raise ConnectionError("the browser closed the connection")
            if opcode == 9:
                self.send(payload, 10)
                continue
            if opcode == 10:
                continue
            message += payload
            if final:
                return message.decode("utf-8", "replace")

    def close(self):
        try:
            self.sock.close()
        except OSError:
            pass


class Browser:
    def __init__(self, size=(1920, 1080)):
        program = find()
        if not program:
            raise SystemExit("No Chrome, Edge, Chromium or Brave was found. Install one, or set DECK_BROWSER to its path.")
        self.program = program
        self.profile = tempfile.mkdtemp(prefix="deck-browser-")
        args = [program, "--headless=new", "--remote-debugging-port=0", f"--user-data-dir={self.profile}", "--no-first-run",
                "--no-default-browser-check", "--disable-extensions", "--hide-scrollbars", "--mute-audio",
                "--autoplay-policy=no-user-gesture-required", "--disable-popup-blocking", "--disable-background-timer-throttling",
                "--disable-renderer-backgrounding", "--disable-backgrounding-occluded-windows", "--force-device-scale-factor=1",
                "--disable-features=Translate,MediaRouter", f"--window-size={size[0]},{size[1]}", "about:blank"]
        if os.environ.get("DECK_BROWSER_NO_SANDBOX") or (hasattr(os, "geteuid") and os.geteuid() == 0):
            args.insert(1, "--no-sandbox")
        self.process = subprocess.Popen(args, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        port_file = os.path.join(self.profile, "DevToolsActivePort")
        deadline = time.monotonic() + 30
        while not (os.path.exists(port_file) and len(open(port_file).read().split("\n")) >= 2):
            if self.process.poll() is not None or time.monotonic() > deadline:
                self.close()
                raise SystemExit(f"{program} did not start headless. If it runs in a container, set DECK_BROWSER_NO_SANDBOX=1.")
            time.sleep(0.05)
        port, path = open(port_file).read().split("\n")[:2]
        self.socket = Socket(f"ws://127.0.0.1:{port}{path}")
        self.next_id = 0
        self.handlers = collections.defaultdict(list)
        self.events = collections.deque(maxlen=4000)

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()

    def version(self):
        return self.call("Browser.getVersion").get("product", "")

    def notify(self, method, params=None, session=None):
        """Sends a command without waiting for its answer (used from inside event handlers)."""
        self.next_id += 1
        message = {"id": self.next_id, "method": method, "params": params or {}}
        if session:
            message["sessionId"] = session
        self.socket.send(json.dumps(message))
        return self.next_id

    def take(self, deadline):
        """Reads one message; runs the handlers of an event; returns the message."""
        message = json.loads(self.socket.receive(deadline))
        if "method" in message:
            self.events.append(message)
            for handler in self.handlers.get(message["method"], ()):
                handler(message.get("params", {}), message.get("sessionId"))
        return message

    def call(self, method, params=None, session=None, timeout=45):
        ident = self.notify(method, params, session)
        deadline = time.monotonic() + timeout
        while True:
            try:
                message = self.take(deadline)
            except TimeoutError:
                raise TimeoutError(f"{method} did not answer in {timeout} s") from None
            if message.get("id") == ident:
                if "error" in message:
                    raise RuntimeError(f"{method}: {message['error'].get('message')}")
                return message.get("result", {})

    def pump(self, seconds):
        """Lets time pass while events keep being handled."""
        deadline = time.monotonic() + seconds
        while time.monotonic() < deadline:
            try:
                self.take(deadline)
            except TimeoutError:
                return

    def until(self, test, timeout=10, every=0.05):
        """Waits until test() is truthy and returns its value, or None after the timeout."""
        deadline = time.monotonic() + timeout
        while True:
            value = test()
            if value or time.monotonic() > deadline:
                return value or None
            self.pump(every)

    def on(self, method, handler):
        self.handlers[method].append(handler)

    def page(self, size=(1920, 1080), target=None, block_web=False):
        return Page(self, size, target, block_web)

    def targets(self):
        return self.call("Target.getTargets")["targetInfos"]

    def close(self):
        try:
            self.notify("Browser.close")
            self.process.wait(timeout=5)
        except Exception:
            pass
        if getattr(self, "socket", None):
            self.socket.close()
        if self.process.poll() is None:
            self.process.kill()
            self.process.wait()
        shutil.rmtree(self.profile, ignore_errors=True)


class Page:
    def __init__(self, browser, size=(1920, 1080), target=None, block_web=False):
        self.b = browser
        self.target = target or browser.call("Target.createTarget", {"url": "about:blank"})["targetId"]
        self.session = browser.call("Target.attachToTarget", {"targetId": self.target, "flatten": True})["sessionId"]
        self.errors, self.requests, self.failed, self.blocked = [], [], [], []
        self.loaded = 0
        urls = {}
        mine = lambda handler: (lambda params, session: handler(params) if session == self.session else None)
        browser.on("Runtime.exceptionThrown", mine(lambda p: self.errors.append(
            (p["exceptionDetails"].get("exception") or {}).get("description") or p["exceptionDetails"].get("text", "error"))))
        browser.on("Log.entryAdded", mine(lambda p: self.errors.append(p["entry"]["text"] + " " + p["entry"].get("url", ""))
                                          if p["entry"]["level"] == "error" else None))

        def asked(p):
            urls[p["requestId"]] = p["request"]["url"]
            self.requests.append(p["request"]["url"])
        browser.on("Network.requestWillBeSent", mine(asked))
        browser.on("Network.loadingFailed", mine(lambda p: self.failed.append((urls.get(p["requestId"], "?"), p.get("errorText", "")))
                                                 if not p.get("canceled") else None))
        browser.on("Page.loadEventFired", mine(lambda p: setattr(self, "loaded", self.loaded + 1)))
        for domain in ("Page", "Runtime", "Network", "Log"):
            self.call(domain + ".enable")
        if block_web:
            def paused(p):
                self.blocked.append(p["request"]["url"])
                browser.notify("Fetch.failRequest", {"requestId": p["requestId"], "errorReason": "BlockedByClient"}, self.session)
            browser.on("Fetch.requestPaused", mine(paused))
            self.call("Fetch.enable", {"patterns": [{"urlPattern": "http://*"}, {"urlPattern": "https://*"}]})
        if size:
            self.size(*size)

    def call(self, method, params=None, timeout=45):
        return self.b.call(method, params, self.session, timeout)

    def size(self, width, height):
        self.call("Emulation.setDeviceMetricsOverride", {"width": width, "height": height, "deviceScaleFactor": 1, "mobile": False})

    def media(self, reduced_motion=False, kind=""):
        self.call("Emulation.setEmulatedMedia", {"media": kind, "features": [
            {"name": "prefers-reduced-motion", "value": "reduce" if reduced_motion else ""}]})

    def goto(self, url, timeout=45):
        before = self.loaded
        self.call("Page.navigate", {"url": url})
        if not self.b.until(lambda: self.loaded > before, timeout):
            raise TimeoutError(f"{url} did not finish loading in {timeout} s")

    def eval(self, expression, timeout=45):
        result = self.call("Runtime.evaluate", {"expression": expression, "returnByValue": True, "awaitPromise": True,
                                                "userGesture": True}, timeout)
        if "exceptionDetails" in result:
            details = result["exceptionDetails"]
            raise RuntimeError((details.get("exception") or {}).get("description") or details.get("text", "script error"))
        return result["result"].get("value")

    def key(self, key):
        code = KEYS.get(key, ord(key.upper()) if len(key) == 1 else 0)
        base = {"key": key, "code": key if len(key) > 1 else "Key" + key.upper(), "windowsVirtualKeyCode": code,
                "nativeVirtualKeyCode": code}
        self.call("Input.dispatchKeyEvent", {"type": "rawKeyDown", **base})
        self.call("Input.dispatchKeyEvent", {"type": "keyUp", **base})

    def shot(self, path, full=False, quality=84):
        params = {"format": "png" if path.lower().endswith(".png") else "jpeg", "captureBeyondViewport": bool(full)}
        if params["format"] == "jpeg":
            params["quality"] = quality
        if full:
            size = self.call("Page.getLayoutMetrics")["cssContentSize"]
            params["clip"] = {"x": 0, "y": 0, "width": size["width"], "height": min(size["height"], 12000), "scale": 1}
        data = self.call("Page.captureScreenshot", params, timeout=90)["data"]
        with open(path, "wb") as handle:
            handle.write(base64.b64decode(data))

    def pdf(self, path):
        data = self.call("Page.printToPDF", {"printBackground": True, "preferCSSPageSize": True}, timeout=180)["data"]
        with open(path, "wb") as handle:
            handle.write(base64.b64decode(data))

    def wait(self, seconds):
        self.b.pump(seconds)

    def close(self):
        try:
            self.b.call("Target.closeTarget", {"targetId": self.target})
        except Exception:
            pass
