"""Private per-chat records and per-task snapshots. No commands run in the user's Git repo."""

from contextlib import contextmanager
import fcntl
import os
from pathlib import Path
import re
import secrets
import shutil
import subprocess

from .files import atomic, digest, inventory, key, need, parse, private, read


class Store:
    def __init__(self, path, host, session, project):
        self.home = Path(path)
        self.host = host
        self.session = session
        self.project = Path(project)
        self.name = key([host, session])
        self.record = self.home / (self.name + ".json")
        self.prefs = self.home / "preferences.json"

    def initialize(self):
        self.home.mkdir(parents=True, mode=0o700, exist_ok=True)
        private(self.home)
        with self.lock():
            if not self.prefs.exists():
                atomic(self.prefs, {"git": True})

    @contextmanager
    def lock(self):
        # The directory itself survives acceptance. No stale per-run lock files.
        fd = os.open(private(self.home), os.O_DIRECTORY | os.O_RDONLY | os.O_NOFOLLOW)
        try:
            fcntl.flock(fd, fcntl.LOCK_EX)
            yield
        finally:
            os.close(fd)

    def preferences(self):
        return parse(read(self.home, self.prefs.name)[0])

    def load(self):
        data = read(self.home, self.record.name)[0]
        if data is None:
            return {}
        state = parse(data)
        need((state["session"], state["host"], state["project"]) ==
             (self.session, self.host, str(self.project)),
             "This conversation's pending work belongs to another folder or host.")
        return state

    def save(self, state):
        if not state.keys() - {"session", "host", "project"}:
            self.record.unlink(missing_ok=True)
        else:
            state.update(session=self.session, host=self.host, project=str(self.project))
            atomic(self.record, state)

    def park(self, state):
        """Detach a canceled task from routing without disturbing any of its snapshots."""
        for field in ("active", "armed", "preview", "held_reply", "draft"):
            state.pop(field, None)
        state["phase"] = "canceled"
        self.save(state)
        archived = self.home / (self.name + "." + state["task"] + ".canceled.json")
        need(not archived.exists(), "A retained record already exists. The work was kept.")
        self.record.rename(archived)
        state.clear()

    def start(self):
        task = secrets.token_hex(16)
        root = self.home / task
        root.mkdir(mode=0o700)
        return {"task": task, "directory": root.stat().st_ino,
                "mode": "git" if self.preferences()["git"] and shutil.which("git") else "copy",
                "revisions": [], "agents": {}, "attempt": 0, "manifest": {}}


def put(root, name, data, mode=0o600):
    path = root / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    path.chmod(mode)


def initial_copy(root, name, data, mode=0o600):
    """Resume a partial baseline only where this exact confirmed copy already exists."""
    path = root / name
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        present, meta = read(root, name)
        need(present == data and meta["mode"] == mode,
             f"Interrupted snapshot has different contents at {path}. File retained.")
        return
    with path.open("xb") as target:
        target.write(data)
        os.fchmod(target.fileno(), mode)


def files(root, git=False):
    listing = {}
    for folder, dirs, names in os.walk(root):
        for name in names:
            path = Path(folder, name)
            relative = str(path.relative_to(root))
            if git and relative == ".git":
                continue
            data, info = read(root, relative)
            listing[relative] = (info["digest"], info["mode"])
    return listing


class Snapshots:
    """A session lock protects the state used for all methods below."""

    def __init__(self, store, state):
        self.store = store
        self.state = state
        need(len(state["task"]) == 32 and all(c in "0123456789abcdef" for c in state["task"]),
             "Invalid private task location.")
        self.root = store.home / state["task"]
        self.git = state["mode"] == "git"
        self.repo = self.root / "private"
        self.revision = len(state["revisions"])
        self.folder = self.root / str(self.revision)
        self.base = self.folder / "baseline"
        self.work = self.folder / "work"
        self.spec = self.folder / "spec.md"

    def command(self, *args, at=None, data=None):
        # Ignore inherited Git context, hooks, attributes, signing and global filters.
        env = {"PATH": os.defpath, "HOME": str(self.root), "LC_ALL": "C",
               "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1",
               "GIT_ATTR_NOSYSTEM": "1", "GIT_OPTIONAL_LOCKS": "0",
               "GIT_AUTHOR_NAME": "GSD", "GIT_COMMITTER_NAME": "GSD",
               "GIT_AUTHOR_EMAIL": "local@gsd.invalid", "GIT_COMMITTER_EMAIL": "local@gsd.invalid"}
        exe = shutil.which("git", path=os.defpath)
        need(self.git and exe, "Git became unavailable. The private task has been kept.")
        result = subprocess.run([exe, "-c", "core.hooksPath=" + os.devnull,
                                 "-c", "core.autocrlf=false", "-c", "gc.auto=0",
                                 "-c", "maintenance.auto=false", *args],
                                cwd=at or self.repo, env=env, input=data, capture_output=True,
                                timeout=30)
        need(not result.returncode, "Private Git operation failed. " + result.stderr.decode(errors="replace"))
        return result.stdout.decode().strip()

    def checkpoint(self, stage, paths=(), git_update=False):
        """Only progress past durable, inventoried resources."""
        self.capture(paths, git_update=git_update)
        self.current()["stage"] = stage
        self.store.save(self.state)

    def copy_baseline(self, agreement):
        """Take only the confirmed inputs. Bind existing and new destinations."""
        self.base.mkdir(parents=True, exist_ok=True)
        initial_copy(self.folder, "spec.md", agreement["markdown"].encode())
        rev = self.state["revisions"][-1]
        rev.update(spec=digest(self.spec.read_bytes()), originals={}, candidates=[])
        for name in sorted(set(agreement["inputs"] + agreement["outputs"])):
            data, meta = read(self.store.project, name)
            need(meta == agreement["versions"][name], f"{name} changed during the initial snapshot.")
            need(meta or name not in agreement["inputs"], f"Missing input {name}.")
            need(not meta or name in agreement["inputs"],
                 f"{name} already exists. Include it in inputs and disclose replacement first.")
            if name in agreement["outputs"]:
                need(not meta or meta["uid"] == os.getuid(), f"Destination is owned by someone else: {name}.")
            if meta:
                initial_copy(self.base, name, data, meta["mode"])
            rev["originals"][name] = meta
        rev["baseline"] = files(self.base)
        need(set(rev["baseline"]) == set(agreement["inputs"]), "Unexpected baseline file. Work retained.")
        self.checkpoint("baseline", [self.spec, self.base, *(self.base / name for name in rev["baseline"])])

    def prepare_git(self, rev):
        if rev["stage"] == "baseline":
            if self.revision == 1:
                self.repo.mkdir()
                self.command("init", "--template=", "-q", "-b", "spec")
            self.checkpoint("repository", [self.repo], git_update=True)
        if rev["stage"] == "repository":
            put(self.repo, "spec.md", self.spec.read_bytes())
            self.command("add", "--", "spec.md")
            self.command("commit", "-q", "--allow-empty", "-m", f"Specification {self.revision}")
            rev["spec_commit"] = self.command("rev-parse", "HEAD")
            rev["spec_blob"] = self.command("rev-parse", "HEAD:spec.md")
            self.checkpoint("specification", [self.repo / "spec.md"], git_update=True)
        if rev["stage"] == "specification":
            empty = self.command("hash-object", "-w", "-t", "tree", "--stdin", data=b"")
            origin = self.command("commit-tree", empty, "-m", "New isolated work")
            self.command("worktree", "add", "-q", "-b", f"work-{self.revision}", str(self.work), origin)
            rev["work_commit"] = origin
            self.checkpoint("worktree", [self.work, self.work / ".git"], git_update=True)

    def copy_work(self, rev):
        """Continue a partial tree copy without overwriting existing bytes."""
        expected = rev["baseline"]
        allowed = {str(self.work / name) for name in expected}
        for name, info in files(self.work, self.git).items():
            need(name in expected and list(expected[name]) == list(info),
                 f"Unexpected worktree file {name}. The copy was preserved.")

        def copy_one(source, destination):
            need(str(destination) in allowed, "Unexpected input while copying the baseline.")
            name = str(Path(source).relative_to(self.base))
            data, meta = read(self.base, name)
            need([meta["digest"], meta["mode"]] == list(expected[name]), f"Baseline changed at {name}.")
            initial_copy(self.work, name, data, meta["mode"])
            return destination

        shutil.copytree(self.base, self.work, dirs_exist_ok=True, copy_function=copy_one)
        need({p: list(info) for p, info in files(self.work, self.git).items()} ==
             {p: list(info) for p, info in expected.items()}, "The baseline copy is incomplete.")
        self.checkpoint("copied", [self.work, *(self.work / name for name in expected)])

    def create(self, agreement):
        """Each initial handoff resumes at its last verified creation stage."""
        rev = self.current()
        if "stage" not in rev:
            self.copy_baseline(agreement)
        elif rev["stage"] != "worktree":
            self.capture()
        if self.git:
            self.prepare_git(rev)
        elif rev["stage"] == "baseline":
            self.work.mkdir()
            self.checkpoint("worktree", [self.work])
        if rev["stage"] == "worktree":
            self.copy_work(rev)
        need(rev["stage"] == "copied", "Unknown initial snapshot stage. The work was retained.")
        if self.git:
            rev["work_commit"] = self.commit("Baseline")
        rev["sealed"] = True
        self.checkpoint("sealed", git_update=self.git)

    def commit(self, label):
        self.command("add", "-f", "-A", "--", ".", at=self.work)
        self.command("commit", "--allow-empty", "-q", "-m", label, at=self.work)
        return self.command("rev-parse", "HEAD", at=self.work)

    def current(self):
        return self.state["revisions"][-1]

    def candidate(self, number=None):
        return self.folder / f"review-{number or len(self.current()['candidates'])}"

    def freeze(self):
        rev = self.current()
        number = len(rev["candidates"]) + 1
        snapshot = self.candidate(number)
        before = files(self.work, self.git)
        allowed = set(rev["agreement"]["outputs"] or ["answer.txt"])
        need(set(before) <= set(rev["baseline"]) | allowed and all(
            list(before.get(p, ())) == list(info) for p, info in rev["baseline"].items() if p not in allowed),
            "Unexpected work area changes. The original and all private files were retained.")
        c = {"files": before, "id": key([self.revision, number, before])}
        if self.git:
            rev["work_commit"] = c["commit"] = self.commit(f"Candidate {number}")
            self.command("worktree", "add", "-q", "--detach", str(snapshot), c["commit"])
            for name, (_, mode) in before.items():
                (snapshot / name).chmod(mode)
        else:
            shutil.copytree(self.work, snapshot)
        need(files(snapshot, self.git) == before, "Snapshot conversion changed files or metadata.")
        # Compute a complete delta independent of Git. Paths include ignored and untracked files.
        old = rev["baseline"]
        c["diff"] = {p: ("new" if p not in old else "removed" if p not in before else "changed")
                     for p in sorted(set(old) | set(before))
                     if list(before.get(p, ())) != list(old.get(p, ()))}
        rev["candidates"].append(c)
        owned = [snapshot, *(snapshot / name for name in before),
                 *(self.work / name for name in allowed if name in before)]
        if self.git:
            owned.append(snapshot / ".git")
        self.capture(owned, git_update=self.git)
        return c

    def capture(self, owned=(), git_update=False):
        """Only seal the declared results of this operation. Discovery never grants ownership."""
        recorded = self.state["manifest"]
        expected = set()
        for path in owned:
            relative = path.relative_to(self.root)
            expected.add(str(relative))
            expected.update(str(p) for p in relative.parents if str(p) not in recorded)
        current = inventory(self.root)
        if git_update:
            expected.update(name for name in current if self.git_metadata(name))
        unexpected = [name for name in current.keys() | recorded.keys()
                      if current.get(name) != recorded.get(name) and name not in expected]
        need(not unexpected, f"Unexpected changes in private storage. Preserved {', '.join(sorted(unexpected))}.")
        self.state["manifest"] = current

    @staticmethod
    def git_metadata(name):
        """Recognize the metadata produced by this private, template-free Git repository."""
        prefix = "private/.git"
        if name == prefix:
            return True
        if not name.startswith(prefix + "/"):
            return False
        part = name[len(prefix) + 1:]
        return bool(re.fullmatch(
            r"HEAD|COMMIT_EDITMSG|config|index|logs|logs/HEAD|refs/tags|"
            r"(?:logs/)?refs(?:/heads(?:/(?:spec|work-[0-9]+))?)?|"
            r"objects(?:/(?:info|pack|[0-9a-f]{2}(?:/[0-9a-f]{38,62})?))?|"
            r"worktrees(?:/(?:work[0-9]*|review-[0-9]+)(?:/(?:COMMIT_EDITMSG|HEAD|ORIG_HEAD|"
            r"commondir|gitdir|index|logs|logs/HEAD|refs))?)?", part))

    def verify(self, partial=False):
        need(private(self.root).stat().st_ino == self.state["directory"], "Task directory changed.")
        current = inventory(self.root)
        recorded = self.state["manifest"]
        if partial:
            need(all(recorded.get(p) == info for p, info in current.items()),
                 "Unexpected files or changes remain. Cleanup paused.")
            return current
        need(current == recorded, "Private task data, file permissions or Git metadata changed. Work preserved.")
        for i, rev in enumerate(self.state["revisions"], 1):
            frozen = self.root / str(i) / "spec.md"
            need(digest(frozen.read_bytes()) == rev["spec"], "Frozen specification mismatch.")
            if self.git:
                blob = self.command("rev-parse", rev["spec_commit"] + ":spec.md")
                need(blob == rev["spec_blob"] == self.command("hash-object", str(frozen)),
                     "Pinned Git specification mismatch.")
        if self.git:
            refs = {f"refs/heads/work-{i}": rev["work_commit"]
                    for i, rev in enumerate(self.state["revisions"], 1)}
            refs["refs/heads/spec"] = self.current()["spec_commit"]
            actual = self.command("for-each-ref", "--format=%(refname) %(objectname)")
            need(dict(line.split() for line in actual.splitlines()) == refs, "Private Git refs changed.")
            trees = self.command("worktree", "list", "--porcelain")
            need("\nlocked" not in trees and "\nprunable" not in trees, "A worktree is locked or missing.")
            for i, rev in enumerate(self.state["revisions"], 1):
                for j, candidate in enumerate(rev["candidates"], 1):
                    at = self.root / str(i) / f"review-{j}"
                    need(self.command("rev-parse", "HEAD", at=at) == candidate["commit"],
                         "Detached review worktree moved.")
        return current

    def cleanup(self):
        """Remove only sealed resources. Restart after interruption without revisiting delivery."""
        if self.root.exists() or self.root.is_symlink():
            present = self.verify(partial=True)
            for name in sorted(present, key=lambda p: p.count("/"), reverse=True):
                path = self.root / name
                if path.is_dir() and not path.is_symlink():
                    path.rmdir()
                else:
                    need(not path.is_symlink() and digest(path.read_bytes()) == present[name]["digest"],
                         f"{name} changed during cleanup.")
                    path.unlink()
            self.root.rmdir()
        need(not self.root.exists(), "Private cleanup is incomplete.")
