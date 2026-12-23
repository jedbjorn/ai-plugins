"""Track where a project stands. You check items off. Progress, time left and timeline are worked out here.

There is one list per project, shared by all its worktrees and kept outside the repository. Python 3.9+, no packages.
"""

import argparse
from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path
import re
import shlex
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from localpage import (Problem, answer_hook, create, delete, example, line, ran, read, running, serve, show, snapshot, start,
                       store, tell, write)

STATUS = {"needs": "Needs you", "doing": "In progress", "todo": "Not started", "later": "Future scope", "done": "Done"}
RECENT = 10
PUSH_FAILED = re.compile(r"\[rejected\]|\[remote rejected\]|error: failed to push|^fatal: |Everything up-to-date", re.M)


def locate(folder):
    """The same key for every worktree of a repository."""
    folder = Path(folder).resolve()
    try:
        found = subprocess.run(["git", "-C", str(folder), "rev-parse", "--git-common-dir"], capture_output=True,
                               text=True, encoding="utf-8", timeout=10, stdin=subprocess.DEVNULL)
        if found.returncode == 0:
            common = (folder / found.stdout.strip()).resolve()
            folder = common.parent if common.name == ".git" else common
    except (OSError, subprocess.TimeoutExpired):
        pass
    key = hashlib.sha256(os.path.normcase(str(folder)).encode()).hexdigest()[:12]
    return store() / key, folder


def tracker(args):
    path, folder = locate(args.project)
    if not (path / "data.json").is_file():
        raise Problem(f"There is no list for {folder} yet. Start one with new.")
    return path


@contextmanager
def changing(path):
    """One change at a time, also from two chats."""
    lock = path / "lock"
    for attempt in range(100):
        try:
            os.close(os.open(lock, os.O_CREAT | os.O_EXCL))
            break
        except (FileExistsError, PermissionError):
            try:
                if time.time() - lock.stat().st_mtime > 30:
                    lock.unlink()
            except OSError:
                pass
            time.sleep(.1)
    else:
        raise Problem("Another update is still running. Try again.")
    try:
        data = read(path / "data.json")
        yield data
        write(path / "data.json", dict(data, updated=time.time()))
    finally:
        lock.unlink(missing_ok=True)


def words(value, what):
    if not isinstance(value, str) or not value.strip():
        raise Problem(f"{what} needs text.")
    return " ".join(value.split())


def put(item, status, now):
    """The clock is ours. Nobody has to report a time."""
    if status not in STATUS:
        raise Problem(f"Unknown status {status}. Use {', '.join(STATUS)}.")
    if item.get("status") == status:
        return
    if status == "doing":
        item.setdefault("started", now)
    if status == "done":
        item["done"] = now
    else:
        item.pop("done", None)
    if item.get("status") == "needs":
        item.pop("note", None)
    item["status"] = status


def add(data, title, group, status, now, note=None):
    data["last"] = data.get("last", 0) + 1
    item = {"id": str(data["last"]), "title": words(title, "Every item"), "group": group}
    put(item, status, now)
    if note:
        item["note"] = words(note, "A note")
    data["items"].append(item)
    return item


def build(raw, now):
    if not isinstance(raw, dict) or not isinstance(raw.get("groups"), list):
        raise Problem("The file needs a title and a list called groups. See example.")
    data = {"title": words(raw.get("title"), "The title"), "created": now, "updated": now, "items": []}
    for group in raw["groups"]:
        if not isinstance(group, dict) or not isinstance(group.get("items"), list):
            raise Problem("Every group needs a title and a list called items.")
        title = words(group.get("title"), "Every group title")
        for item in group["items"]:
            item = {"title": item} if isinstance(item, str) else item
            if not isinstance(item, dict):
                raise Problem("An item is a text, or an object with title, status and note.")
            made = add(data, item.get("title"), title, item.get("status", "todo"), now, item.get("note"))
            if made["status"] == "done":
                # Finished before anyone was counting, so it says nothing about the pace.
                made["before"] = True
                del made["done"]
    if not data["items"]:
        raise Problem("There is nothing to track.")
    return data


def pace(data, now):
    """Seconds per finished item, fast and slow: the last ten, and everything since the start."""
    ends = sorted(i["done"] for i in data["items"] if i["status"] == "done" and "done" in i)
    if len(ends) < 3 or ends[0] == ends[-1]:
        return None
    window = ends[-RECENT:]
    earlier = [t for t in ends if t < window[0]]
    begin = earlier[-1] if earlier else data["created"]
    counted = len([t for t in ends if t > begin])
    # Counting up to now makes a standstill show.
    rates = (now - begin) / counted, (now - data["created"]) / len(ends)
    return min(rates), max(rates)


def view(path, data, now=None):
    now = now or time.time()
    items = data["items"]
    scope = [i for i in items if i["status"] != "later"]
    left = [i for i in scope if i["status"] != "done"]
    rates = pace(data, now)
    finish = [now + len(left) * r for r in rates] if rates and left else None
    rows, cursor = [], now
    middle = sum(rates) / 2 if rates else None
    for name in dict.fromkeys(i["group"] for i in scope):
        mine = [i for i in scope if i["group"] == name]
        open_ = [i for i in mine if i["status"] != "done"]
        times = [i[k] for i in mine for k in ("started", "done") if k in i]
        row = {"title": name, "done": len(mine) - len(open_), "total": len(mine)}
        if times:
            row["from"] = min(times)
            row["to"] = now if any(i["status"] == "doing" for i in open_) else max(times)
        if open_ and middle:
            # Groups are planned one after the other, in the order of the list.
            row["plan"] = [cursor, cursor + len(open_) * middle]
            cursor = row["plan"][1]
        rows.append(row)
    return {"title": data["title"], "items": items, "updated": data["updated"], "created": data["created"], "now": now,
            "done": len(scope) - len(left), "total": len(scope), "finish": finish, "timeline": rows}


def span(seconds):
    for size, name in ((86400, "day"), (3600, "hour"), (60, "minute")):
        if seconds >= 1.5 * size or name == "minute":
            count = max(1, round(seconds / size))
            return f"{count} {name}{'' if count == 1 else 's'}"


def summary(path, data, finished=()):
    """The line for the chat. finished are the titles that were just checked off."""
    seen = view(path, data)
    left = None
    if seen["finish"]:
        low, high = (span(t - seen["now"]) for t in seen["finish"])
        (a, unit), (b, other) = low.split(), high.split()
        left = f"about {high if low == high else f'{a} to {high}' if unit.rstrip('s') == other.rstrip('s') else f'{low} to {high}'} left"
    needs = sum(i["status"] == "needs" for i in data["items"])
    new = ", ".join(t if len(t) <= 40 else t[:39] + "…" for t in finished[:3]) + (f" and {len(finished) - 3} more" if len(finished) > 3 else "")
    return line(running(path), f"✓ {new}" if new else None, f"{seen['done']} of {seen['total']} done", left,
                f"{needs} need{'s' if needs == 1 else ''} you" if needs else None)


def report(path, data):
    seen = view(path, data)
    out = {"done": f"{seen['done']} of {seen['total']}"}
    if seen["finish"]:
        low, high = (span(t - seen["now"]) for t in seen["finish"])
        out["left"] = low if low == high else f"{low} to {high}"
    for status in ("needs", "doing", "todo", "later"):
        rows = [f"{i['id']} {i['title']}" + (f": {i['note']}" if i.get("note") else "")
                for i in data["items"] if i["status"] == status]
        if rows:
            out[STATUS[status]] = rows
    return out


def new(args):
    try:
        raw = json.loads(Path(args.file).read_text(encoding="utf-8-sig"))
    except (OSError, ValueError) as error:
        raise Problem(f"Could not read {args.file}. {error}")
    path, folder = locate(args.project)
    old = read(path / "data.json")
    if old and not args.replace and any(i["status"] != "done" for i in old["items"]):
        raise Problem(f"This project already has the list {old['title']!r} with open items. Add to it, or use --replace.")
    data = dict(build(raw, time.time()), project=str(folder))
    if old:
        # The page keeps its address.
        write(path / f"old-{int(old['created'])}.json", old)
        write(path / "data.json", data)
    else:
        create(path, data)
    return dict(open_page(args), **report(path, data))


def open_page(args):
    path = tracker(args)
    if getattr(args, "copy", False):
        return snapshot(dict(view(path, read(path / "data.json")), id=path.name), not args.no_browser)
    page = show(path, not args.no_browser)
    return dict(line=summary(path, read(path / "data.json")), **page)


def update(args):
    path = tracker(args)
    now = time.time()
    with changing(path) as data:
        known = {i["id"]: i for i in data["items"]}
        before = {i["id"] for i in data["items"] if i["status"] == "done"}

        def item(ident):
            if ident not in known:
                raise Problem(f"There is no item {ident}. Use show to see them.")
            return known[ident]

        for status in ("done", "doing", "todo", "later"):
            for ident in getattr(args, status) or []:
                put(item(ident), status, now)
        for ident, note in args.needs or []:
            put(item(ident), "needs", now)
            known[ident]["note"] = words(note, "What you need")
        for ident, note in args.note or []:
            item(ident)
            known[ident].pop("note", None)
            if note.strip():
                known[ident]["note"] = words(note, "A note")
        for title in args.add or []:
            add(data, title, words(args.group, "The group"), args.status, now)
    # A page that was open comes back at the same address, for example after a restart.
    if read(path / "session.json", {}).get("port"):
        try:
            start(path, 2)
        except (Problem, OSError):
            pass
    data = read(path / "data.json")
    return dict(line=summary(path, data, [known[i]["title"] for i in dict.fromkeys(args.done or []) if i not in before]), **report(path, data))


def show_list(args):
    path = tracker(args)
    return report(path, read(path / "data.json"))


def projects(args):
    rows = []
    for file in sorted(store().glob("*/data.json")):
        data = read(file)
        seen = view(file.parent, data)
        rows.append(dict(project=data["project"], title=data["title"], done=f"{seen['done']} of {seen['total']}",
                         page="running" if running(file.parent) else "stopped"))
    return rows


def close(args):
    path = tracker(args)
    title = read(path / "data.json")["title"]
    delete(path)
    return dict(title=title, page="closed")


def pushes(command):
    """The folder of the last real git push in a shell command, relative to where it ran, or None."""
    here, found = Path(), None
    for part in re.split(r"&&|\|\||[;|&\n()]", command):
        try:
            tokens = shlex.split(part)
        except ValueError:
            tokens = part.split()
        while tokens and re.match(r"\w+=|(env|command|sudo|time)$", tokens[0]):
            tokens.pop(0)
        if tokens[:1] == ["cd"] and len(tokens) > 1:
            here = here / os.path.expanduser(tokens[1])
        if not tokens or tokens.pop(0) not in ("git", "git.exe"):
            continue
        folder = here
        while tokens and tokens[0].startswith("-"):
            flag = tokens.pop(0)
            if flag in ("-C", "-c", "--git-dir", "--work-tree") and tokens:
                value = tokens.pop(0)
                folder = folder / os.path.expanduser(value) if flag == "-C" else folder
        if tokens[:1] == ["push"] and not {"--dry-run", "-n", "--delete", "-d"} & set(tokens):
            found = folder
    return found


def hook(event):
    """After a push by the main agent: what is open, and the one command to check it off."""
    if event.get("agent_id") or event.get("hook_event_name") != "PostToolUse":
        return None
    command, printed = ran(event)
    folder = pushes(command)
    if folder is None or PUSH_FAILED.search(printed):
        return None
    folder = Path(event.get("cwd") or ".") / folder
    path, _ = locate(folder if folder.is_dir() else event.get("cwd") or ".")
    data = read(path / "data.json")
    if data:
        # Two rules of the hook can match one command.
        if event.get("tool_use_id") and read(path / "push.json") == event["tool_use_id"]:
            return None
        write(path / "push.json", event.get("tool_use_id"))
        lines = [f"State tracks this project ({data['title']}). A push is when finished items get checked off."]
        for status, most in (("doing", 40), ("needs", 20), ("todo", 20)):
            rows = [f"{i['id']} {i['title'][:80]}" for i in data["items"] if i["status"] == status]
            if rows:
                more = f"; and {len(rows) - most} more" if len(rows) > most else ""
                lines.append(f"{STATUS[status]}: {'; '.join(rows[:most])}{more}")
        tool = os.path.abspath(__file__)
        lines.append(f'To update: "{sys.executable}" "{tool}" update --project "{folder}" --done ID... --doing ID... '
                     '--needs ID "what you need from the user". The time and the progress are worked out by the tool. '
                     "If nothing changed, there is nothing to do. The user sees the page, so no summary is needed.")
        return "\n".join(lines)
    # Once per chat, and only a hint.
    asked = read(store() / "asked.json", [])
    session = str(event.get("session_id"))
    if session in asked:
        return None
    store().mkdir(parents=True, mode=0o700, exist_ok=True)
    write(store() / "asked.json", [*asked, session][-200:])
    return ("State has no list for this project. If this push belongs to a large job with many parts or subagents, "
            "the State skill (where-are-we) starts one. For anything smaller there is nothing to do.")


def remind(event):
    note = hook(event)
    return note and {"hookSpecificOutput": {"hookEventName": "PostToolUse", "additionalContext": note}}


def main():
    if sys.argv[1:2] == ["hook"]:
        # Claude Code starts one hook for a push and one for this tool. Codex starts one for both.
        return answer_hook(*[dict(push=remind, line=tell)[name] for name in sys.argv[2:] or ("push", "line")])
    if sys.argv[1:2] == ["_serve"]:
        return serve(store() / Path(sys.argv[2]).name, view, lambda *args: None)
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)

    def command(name, text):
        one = commands.add_parser(name, help=text)
        one.add_argument("--project", default=".", metavar="DIR", help="Default: the current folder")
        return one

    commands.add_parser("example", help="Print a small file in the right format")
    one = command("new", "Start the list from a JSON file and open its page")
    one.add_argument("file")
    one.add_argument("--replace", action="store_true", help="Also when the old list has open items. It is kept beside the new one")
    one.add_argument("--no-browser", action="store_true")
    one = command("update", "Check items off, move them or add some")
    for status in ("done", "doing", "todo", "later"):
        one.add_argument(f"--{status}", nargs="+", metavar="ID", action="extend", help=STATUS[status])
    one.add_argument("--needs", nargs=2, metavar=("ID", "WHAT"), action="append", help="Needs the user, and for what")
    one.add_argument("--note", nargs=2, metavar=("ID", "TEXT"), action="append", help="One line under the item. Empty removes it")
    one.add_argument("--add", metavar="TITLE", action="append", help="A new item, not started. Repeat for more")
    one.add_argument("--group", default="Added later", help="The group for --add")
    one.add_argument("--as", dest="status", choices=("todo", "doing", "later"), default="todo", help="The status for --add")
    command("show", "What is open, as text")
    one = command("open", "Open the page")
    one.add_argument("--copy", action="store_true", help="No local server. A snapshot that does not update")
    one.add_argument("--no-browser", action="store_true")
    commands.add_parser("list", help="All projects on this computer")
    command("close", "Stop the page and delete the list")
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    run = dict(example=lambda args: example(), new=new, update=update, show=show_list, open=open_page,
               list=projects, close=close)[args.command]
    try:
        print(json.dumps(run(args), ensure_ascii=False, indent=1))
    except (Problem, OSError) as error:
        sys.exit(str(error))


if __name__ == "__main__":
    main()
