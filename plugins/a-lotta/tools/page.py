"""Open a page of questions or decisions in the browser and collect what the user sends back.

The page is served on this computer only. Every command prints JSON. Python 3.9+, no packages.
"""

import argparse
import json
import os
from pathlib import Path
import re
import secrets
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from localpage import (KIND, Problem, answer_hook, count, create, delete, example, line, read, running, serve, show, snapshot,
                       store, tell, write)

BATCH = 10


def folder(ident):
    path = store() / ident
    if not re.fullmatch(r"[0-9a-z-]{1,60}", ident) or not (path / "data.json").is_file():
        raise Problem(f"There is no open page called {ident}. Use list to see them.")
    return path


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


def summary(path, data, left, sent=None):
    """The line for the chat. sent is how much has just come in."""
    if KIND == "questions":
        parts = [f"{count(sent, 'answer')} in" if sent else None, f"{count(len(left), 'question')} open" if left else "all done"]
    else:
        clashes = sum("options" in i and i["id"] in left for i in items(data))
        parts = [f"{count(sent, 'review')} in" if sent else None, f"{count(len(left), 'decision')} to check" if left else "all checked",
                 count(clashes, "conflict") if clashes else None]
    return line(running(path) if left else None, *parts)


def view(path, data):
    return dict(data, gone=gone(events(path)))


def receive(path, name, body):
    if name not in ("send", "dismiss", "reopen"):
        raise ValueError(name)
    known = {i["id"] for i in items(read(path / "data.json"))}
    event = dict(type=name, ids=[i for i in body["ids"] if i in known], at=time.strftime("%Y-%m-%dT%H:%M:%S%z"))
    if name == "send":
        event["result"] = dict(body["result"])
    with open(path / "answers.jsonl", "a", encoding="utf-8") as file:
        file.write(json.dumps(event, ensure_ascii=False) + "\n")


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
        return dict(snapshot(dict(data, id=secrets.token_hex(4)), not args.no_browser),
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
        create(path, data)
    page = show(path, not args.no_browser)
    data = read(path / "data.json")
    left = still_open(data, events(path))
    return dict(line=summary(path, data, left), id=path.name, **page, open=len(left), batches=-(-len(left) // BATCH))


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
    if sent:
        number = sum(len(r.get("answers", [])) for r in sent) if KIND == "questions" else len(sent)
        out = dict(line=summary(path, data, left, number), **out)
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
    left = still_open(data, events(path))
    return dict(line=summary(path, data, left), id=args.id, open=left)


def pages(args):
    rows = []
    for file in sorted(store().glob("*/data.json")):
        path, data = file.parent, read(file)
        log = events(path)
        rows.append(dict(id=path.name, title=data["title"], open=len(still_open(data, log)),
                         unread=len(log) - read(path / "read.json", 0), page="running" if running(path) else "stopped"))
    return rows


def close(args):
    path = folder(args.id)
    unread = len(events(path)) - read(path / "read.json", 0)
    if unread and not args.discard:
        raise Problem("There are answers here that nobody has read. Read them first.")
    delete(path)
    return dict(id=args.id, page="closed")


def main():
    if sys.argv[1:2] == ["hook"]:
        return answer_hook(tell)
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
        return serve(folder(sys.argv[2]), view, receive)
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    run = dict(example=lambda args: example(), open=open_page, answers=answers, withdraw=withdraw, list=pages, close=close)[args.command]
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
