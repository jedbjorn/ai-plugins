"""Portable GSD copies. The coordinator handles consent, assignments and review in chat."""

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path, PurePosixPath
import re
import secrets
import shutil
import stat
import subprocess
import sys
import tempfile
import unicodedata


class Blocked(Exception):
    """Stop the affected action without substituting a less safe one."""


def need(condition, reason):
    if not condition:
        raise Blocked(reason)


def parse(text):
    def pairs(items):
        result = {}
        for key, value in items:
            need(key not in result, f"Duplicate field {key!r}.")
            result[key] = value
        return result

    obj = json.loads(text, object_pairs_hook=pairs)
    need(isinstance(obj, dict), "Expected one JSON object.")
    return obj


def digest(data):
    return sha256(data).hexdigest()


def key(data):
    return digest(json.dumps(data, sort_keys=True, ensure_ascii=False).encode())


def text(value):
    return isinstance(value, str) and bool(value.strip())


def check_path(name):
    need(text(name) and not any(ord(c) < 32 or ord(c) == 127 for c in name),
         "Use a plain relative file name.")
    parts = name.split("/")
    need("\\" not in name and ":" not in name and all(
        part and part.casefold() not in {".", "..", ".git", ".gitattributes"} for part in parts),
         f"Unsafe or Git-controlled path {name!r}.")
    return PurePosixPath(name)


def paths(items):
    need(isinstance(items, list), "List relative paths using forward slashes.")
    for name in items:
        parts = check_path(name).parts
        need(all(not p.endswith((" ", ".")) and not re.fullmatch(
            r"(?:aux|con|prn|nul|com[0-9¹²³]|lpt[0-9¹²³]|conin\$|conout\$)(?:\..*)?", p, re.I)
                 and not any(c in p for c in '<>"|?*') for p in parts), f"Invalid file name {name!r}.")
    need(len(items) == len(set(items)), "List each path only once.")
    return items


def plain(path):
    info = path.lstat()
    need(not stat.S_ISLNK(info.st_mode) and not getattr(info, "st_file_attributes", 0) & 0x400,
         f"Refusing a link or redirected path at {path}.")
    return info


def inspect(root, name):
    """Check all ancestors and identify the current version without following file links."""
    current = root
    for part in ("", *check_path(name).parts[:-1]):
        current = current / part
        need(stat.S_ISDIR(plain(current).st_mode), f"Expected an existing folder at {current}.")
    target = root / name
    try:
        info = plain(target)
    except FileNotFoundError:
        return None, None
    need(stat.S_ISREG(info.st_mode) and info.st_nlink == 1 and not info.st_mode & 0o7000,
         f"Expected a single ordinary file at {target}.")
    with target.open("rb") as f:
        need(os.path.samestat(info, os.fstat(f.fileno())), f"{target} changed while opening.")
        data = f.read()
    # APFS and NTFS can update access time simply because we read the file.
    after = plain(target)
    need(os.path.samestat(info, after) and len(data) == info.st_size == after.st_size
         and after.st_mtime_ns == info.st_mtime_ns and after.st_mode == info.st_mode
         and after.st_nlink == 1, f"{target} changed while copying.")
    return data, [digest(data), info.st_dev, info.st_ino, info.st_mode, info.st_mtime_ns]


def put(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("xb") as f:
        f.write(data)


class GitUnavailable(Blocked):
    pass


def git(repo, *args):
    """Use only the disposable repository. Ignore host hooks, filters and inherited checkout state."""
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith("GIT_")}
    env.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1", GIT_ATTR_NOSYSTEM="1",
               GIT_AUTHOR_NAME="GSD", GIT_COMMITTER_NAME="GSD",
               GIT_AUTHOR_EMAIL="local@gsd.invalid", GIT_COMMITTER_EMAIL="local@gsd.invalid")
    try:
        subprocess.run(["git", "-c", "core.hooksPath=" + os.devnull, "-c", "core.autocrlf=false",
                        "-c", "gc.auto=0", *args], cwd=repo, env=env, check=True, timeout=60,
                       stdout=subprocess.DEVNULL, stdin=subprocess.DEVNULL, stderr=subprocess.PIPE)
    except (OSError, subprocess.SubprocessError) as error:
        raise GitUnavailable(f"Git could not run {args[0]}. Use plain copies.") from error


def folder(task):
    need(isinstance(task, str) and re.fullmatch("[0-9a-f]{24}", task), "Expected a GSD task ID.")
    return Path(tempfile.gettempdir()).resolve() / ("gsd-" + task)


def record(root, state):
    tmp = root / (secrets.token_hex(8) + ".tmp")
    put(tmp, json.dumps(state, ensure_ascii=False).encode())
    tmp.replace(root / "task.json")


def load(task):
    root = folder(task)
    info = plain(root)
    if os.name == "posix":
        need(info.st_uid == os.getuid() and not info.st_mode & 0o077, "Expected private task storage.")
    state = parse(inspect(root, "task.json")[0])
    need(state["task"] == task and state["project"] == str(Path.cwd().resolve()),
         "This task belongs to another folder.")
    paths(list(state["originals"]))
    paths(state["outputs"])
    need(isinstance(state["attempt"], int) and 0 <= state["attempt"] <= 4, "Invalid attempt.")
    return root, state


def describe(data):
    """Portable evidence for reviewers whose file viewer hides final newlines."""
    if data is None:
        return None
    result = {"bytes": len(data), "sha256": digest(data)}
    if len(data) <= 1024 and b"\0" not in data:
        try:
            result["utf8"] = data.decode("utf-8")
        except UnicodeDecodeError:
            pass
    return result


def assign(root, state, role, candidate=None):
    """Give each worker a fresh checkout. The coordinator's agreement never enters Git."""
    base = root / "baseline"
    work = root / f"{role}-{state['attempt']}"
    if state["git"]:
        git(base, "worktree", "add", "-q", "--detach", str(work), "HEAD")
    else:
        work.mkdir()
    (work / "files").mkdir(exist_ok=True)
    put(work / "spec.md", state["spec"].encode())
    for name, version in state["originals"].items():
        if version:
            source = inspect(base / "files", name)[0]
            need(digest(source) == version[0], f"Source snapshot changed at {name}.")
            if not state["git"]:
                put(work / "files" / name, source)
            if role == "review":
                put(work / "before" / name, source)
        else:
            (work / "files" / name).parent.mkdir(parents=True, exist_ok=True)
    if candidate is not None:
        for name, data in candidate.items():
            (work / "files" / name).write_bytes(data)
    if role == "review":
        comparison = {}
        for name, data in candidate.items():
            before = inspect(work / "before", name)[0] if state["originals"][name] else None
            after = inspect(work / "files", name)[0]
            need(after == data, f"Could not verify review copy at {name}.")
            comparison[name] = {"before": describe(before), "after": describe(after)}
        put(work / "comparison.json", json.dumps(comparison, indent=2).encode())
    state["role"] = role
    record(root, state)
    return dict(task=state["task"], role=role, folder=str(work), attempt=state["attempt"],
                storage="worktree" if state["git"] else "copies")


def begin(spec, inputs, outputs, *, copies=False):
    need(text(spec) and paths(outputs), "Supply the agreed text and at least one file output.")
    names = sorted(set(paths(inputs) + outputs))
    folded = [unicodedata.normalize("NFC", n).casefold() for n in names]
    need(len(set(folded)) == len(names), "Use distinct names even on case-insensitive disks.")
    project = Path.cwd().resolve()
    task = secrets.token_hex(12)
    root = folder(task)
    root.mkdir(mode=0o700)
    try:
        base = root / "baseline"
        (base / "files").mkdir(parents=True)
        state = dict(task=task, project=str(project), spec=spec, outputs=outputs, originals={},
                     attempt=0, git=bool(not copies and shutil.which("git")))
        for name in names:
            data, version = inspect(project, name)
            need(bool(version) == (name in inputs), f"List every existing destination in inputs. Check {name}.")
            state["originals"][name] = version
            if version:
                put(base / "files" / name, data)
        if state["git"]:
            git(base, "init", "-q", "--template=")
            if inputs:
                git(base, "add", "-f", "--", "files")
            git(base, "commit", "-q", "--allow-empty", "-m", "Agreed input copies")
        return assign(root, state, "implementation")
    except GitUnavailable:
        # A launcher on PATH does not mean the underlying Git tools are installed.
        clean(root)
        if copies:
            raise
        return begin(spec, inputs, outputs, copies=True)
    except Exception:
        clean(root)
        raise


def candidate(root, state):
    work = root / f"{state['role']}-{state['attempt']}"
    plain(work)
    outputs = {}
    for name, version in state["originals"].items():
        data, info = inspect(work / "files", name)
        need(info, f"Missing file in the assigned copy at {name}.")
        if name in state["outputs"]:
            need(not version or info[0] != version[0], f"No change to requested output {name}.")
            outputs[name] = data
        else:
            need(info[0] == version[0], f"Unexpected change to input {name}.")
    return outputs


def identity(state, outputs):
    return key([state["task"], state["attempt"], {n: digest(data) for n, data in outputs.items()}])


def review(task):
    root, state = load(task)
    need(state["role"] == "implementation", "This task already has a review copy.")
    outputs = candidate(root, state)
    state["candidate"] = identity(state, outputs)
    return dict(assign(root, state, "review", outputs), candidate=state["candidate"])


def repair(task):
    root, state = load(task)
    need(not state.get("saving") and state["attempt"] < 4, "No correction available.")
    outputs = None
    if state["role"] == "review":
        outputs = candidate(root, state)
        need(identity(state, outputs) == state.pop("candidate"), "The review copy changed.")
    else:
        # An incomplete implementation cannot be reviewed. Start from the clean inputs.
        need(state["role"] == "implementation", "Invalid assignment.")
    state["attempt"] += 1
    return assign(root, state, "implementation", outputs)


def clean(root):
    # Git marks loose objects read-only on Windows.
    def writable(function, path, error):
        if os.name != "nt" or not isinstance(error[1], PermissionError):
            raise error[1]
        plain(Path(path))
        os.chmod(path, stat.S_IWRITE)
        function(path)

    shutil.rmtree(root, onerror=writable)


def save(task, fingerprint):
    """Check all destinations before writing. Retain the source copies on any error."""
    root, state = load(task)
    need(state["role"] == "review" and state["candidate"] == fingerprint, "Stale preview.")
    outputs = candidate(root, state)
    need(identity(state, outputs) == fingerprint, "The review copy changed.")
    project = Path(state["project"])
    for name, expected in state["originals"].items():
        current = inspect(project, name)[1]
        if state.get("saving") and name in outputs and current and current[0] == digest(outputs[name]):
            continue
        need(current == expected, f"{name} changed outside GSD. Reconcile it before saving.")
    state["saving"] = True
    record(root, state)
    for name, data in outputs.items():
        path = project / name
        current = inspect(project, name)[1]
        if current and current[0] == digest(data):
            continue
        need(current == state["originals"][name], f"{name} changed during delivery.")
        # Updating an existing file in place retains permissions, groups, ACLs and metadata.
        with path.open("r+b" if current else "xb") as f:
            if current:
                info = os.fstat(f.fileno())
                need([info.st_dev, info.st_ino] == current[1:3] and info.st_nlink == 1 and
                     digest(f.read()) == current[0], f"{name} changed while opening.")
                f.seek(0)
            f.write(data)
            f.truncate()
            f.flush()
            os.fsync(f.fileno())
    for name, data in outputs.items():
        need(inspect(project, name)[0] == data, f"Could not verify {name}. Copies retained at {root}.")
    clean(root)
    return dict(saved=list(outputs), cleanup="complete")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest="action", required=True)
    start = actions.add_parser("begin")
    start.add_argument("request", nargs="?", type=Path)
    start.add_argument("--copies", action="store_true")
    for action in ("review", "repair", "save"):
        cmd = actions.add_parser(action)
        cmd.add_argument("task")
        if action == "save":
            cmd.add_argument("candidate")
    args = parser.parse_args()
    if args.action == "begin":
        req = parse(args.request.read_bytes() if args.request else sys.stdin.buffer.read())
        return begin(req["spec"], req["inputs"], req["outputs"], copies=args.copies)
    if args.action == "save":
        return save(args.task, args.candidate)
    return (review if args.action == "review" else repair)(args.task)


if __name__ == "__main__":
    try:
        print(json.dumps(main()))
    except (Blocked, KeyError, ValueError, OSError, subprocess.SubprocessError) as error:
        sys.exit(f"GSD stopped. {error}")
