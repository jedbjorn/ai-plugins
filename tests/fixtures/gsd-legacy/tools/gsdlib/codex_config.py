"""Resolve the local CLI configuration that can affect a protected GSD handoff.

See the loader and agent-role references in tests/gsd-host-checks.md. Do not
start another Codex instance or run Git in a user's checkout from a hook.
"""

import os
from pathlib import Path
import re
import stat
import tomllib

from .files import Blocked, PLUGIN, need

READER = "gsd-reader"
SYSTEM = Path("/etc/codex")


def load(path, *, optional=False):
    try:
        if optional and not path.exists() and not path.is_symlink():
            return {}
        need(path.is_file() and path.resolve() == path, f"Unexpected Codex file at {path}.")
        with path.open("rb") as f:
            return tomllib.load(f)
    except (OSError, ValueError) as exc:
        raise Blocked(f"Cannot verify Codex settings in {path}.") from exc


def table(data, name, path):
    result = data.get(name, {})
    need(isinstance(result, dict), f"Invalid {name} in {path}.")
    return result


def cli_profile(argv):
    """Only direct local CLI sessions have an observable launch configuration."""
    profile = None
    args = iter(argv)
    for arg in args:
        if arg == "--":
            break
        if arg in {"-p", "--profile"}:
            profile = next(args, "")
        elif arg.startswith("--profile="):
            profile = arg.split("=", 1)[1]
        elif arg.startswith("-p") and len(arg) > 2:
            profile = arg[2:].removeprefix("=")
        elif arg in {"--ignore-project-config", "--ignore-user-config"}:
            raise Blocked(f"Cannot verify protected Codex configuration with {arg}.")
        elif arg in {"-c", "--config"} or arg.startswith(("-c", "--config=")):
            override = next(args, "") if arg in {"-c", "--config"} else (
                arg.split("=", 1)[1] if arg.startswith("--") else arg[2:].removeprefix("="))
            key = override.split("=", 1)[0].split(".", 1)[0].strip().strip("\"'")
            need(key not in {"agents", "features", "mcp_servers", "projects", "project_root_markers", "profile"},
                 "Cannot verify a command-line override of protected Codex configuration.")
    if profile is not None:
        need(re.fullmatch(r"[a-zA-Z0-9_-]+", profile), "Invalid Codex profile name.")
    return profile


def marker_root(cwd, markers):
    for parent in (cwd, *cwd.parents):
        for marker in markers:
            candidate = parent / marker
            if marker == ".git" and candidate.is_dir() and not (candidate / "HEAD").exists():
                continue
            if candidate.exists():
                return parent
    return None


def git_trust_root(checkout):
    """A linked checkout inherits trust only from its registered main repository."""
    if checkout is None or (checkout / ".git").is_dir():
        return checkout

    def metadata(path):
        if path.is_symlink() or not path.is_file() or path.stat().st_size > 65536:
            return ""
        return os.fsdecode(path.read_bytes().strip())

    def pointer(path):
        text = metadata(path)
        if text.startswith("gitdir: ") and text[8:].strip():
            return Path(os.path.abspath(path.parent / text[8:].strip()))

    linked = pointer(checkout / ".git")
    if not linked or linked.is_symlink() or not linked.is_dir():
        return None
    current = linked.resolve()
    common = current.parent.parent
    backlink = current / metadata(current / "gitdir")
    if (current.parent.name != "worktrees" or backlink.name != ".git" or
            backlink.parent.resolve() != checkout or
            (current / metadata(current / "commondir")).resolve() != common):
        return None
    main = linked.parents[2]
    target = main / ".git"
    git_dir = target if target.is_dir() else pointer(target)
    if git_dir and git_dir.resolve() == common:
        return main


def layers(home, cwd, profile):
    """Resolve trust before reading any project layer. A project cannot trust itself."""
    markers = [".git"]
    trust = {}
    paths = [SYSTEM / "config.toml", home / "config.toml"]
    if profile:
        paths.append(home / (profile + ".config.toml"))
    for path in paths:
        config = load(path, optional=True)
        markers = config.get("project_root_markers", markers)
        need(isinstance(markers, list) and all(isinstance(m, str) for m in markers),
             f"Invalid project_root_markers in {path}.")
        for name, project in table(config, "projects", path).items():
            need(isinstance(project, dict), f"Invalid projects entry in {path}.")
            if "trust_level" in project:
                level = project["trust_level"]
                need(level in ("trusted", "untrusted"), f"Invalid trust level in {path}.")
                trust[name] = level
        yield path, config

    root = marker_root(cwd, markers) or cwd
    repo = git_trust_root(marker_root(cwd, [".git"]))
    ancestors = (cwd, *cwd.parents)
    for directory in reversed(ancestors[:ancestors.index(root) + 1]):
        decision = next((trust[str(key)] for p in (directory, root, repo) if p
                         for key in (p.resolve(), p) if str(key) in trust), None)
        folder = directory / ".codex"
        if decision != "trusted" or not folder.is_dir() or folder.resolve() == home:
            continue
        need(folder == folder.resolve(), f"Redirected Codex project configuration at {folder}.")
        path = folder / "config.toml"
        yield path, load(path, optional=True)


def definitions(directory):
    need(not directory.is_symlink(), f"Redirected Codex agents directory at {directory}.")
    if directory.exists():
        for path in sorted(directory.iterdir()):
            if path.is_dir():
                yield from definitions(path)
            elif path.suffix == ".toml":
                yield path


def reader(home, cwd, argv):
    """Return whether the exact installed reader is available. Reject active collisions."""
    expected = PLUGIN / "native" / (READER + ".toml")
    installed = home / "agents" / expected.name
    present = installed.exists() or installed.is_symlink()
    if present:
        info = installed.lstat()
        need(stat.S_ISREG(info.st_mode) and installed.resolve() == installed and info.st_nlink == 1
             and info.st_uid == os.getuid() and not info.st_mode & 0o022
             and installed.read_bytes() == expected.read_bytes(),
             f"Untrusted GSD reader profile at {installed}.")

    servers, flags, scanned = {}, {}, set()
    for path, config in layers(home, cwd, cli_profile(argv)):
        for section, key in (("features", "multi_agent"), ("agents", "enabled")):
            group = table(config, section, path)
            if key in group:
                flags[(section, key)] = group[key], path
        # Codex merges server fields. Omitting enabled preserves a previous false.
        for name, server in table(config, "mcp_servers", path).items():
            need(isinstance(server, dict), f"Invalid MCP server configuration in {path}.")
            if "enabled" in server or name not in servers:
                servers[name] = server.get("enabled", True), path

        for name, role in table(config, "agents", path).items():
            need(name.strip() != READER, f"Another Codex agent overrides {READER} in {path}.")
            if isinstance(role, dict) and "config_file" in role:
                reference = role["config_file"]
                need(isinstance(reference, str), f"Invalid agent reference in {path}.")
                source = Path(os.path.abspath(path.parent / reference))
                need(str(load(source).get("name", "")).strip() != READER,
                     f"Another Codex agent overrides {READER} in {source}, referenced by {path}.")
        if path.parent not in scanned:
            scanned.add(path.parent)
            for source in definitions(path.parent / "agents"):
                if source != installed:
                    need(str(load(source).get("name", "")).strip() != READER,
                         f"Another Codex agent overrides {READER} in {source}.")
    for enabled, path in servers.values():
        need(enabled is False, f"Cannot verify MCP server write access in {path}.")
    for enabled, path in flags.values():
        need(enabled is True, f"Native delegation is disabled or unverifiable in {path}.")
    return present
