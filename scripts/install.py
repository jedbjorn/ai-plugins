"""Install one plugin with the host's own marketplace manager, then exercise the installed package."""

import argparse
from contextlib import contextmanager, nullcontext
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

from verify_plugins import PRODUCTS, ROOT, package, require, verify

REPO = "jedbjorn/ai-plugins"
SOURCE = f"https://github.com/{REPO}.git"
CATALOG = {"claude": "ai-plugins", "chatgpt": "video-tools", "codex": "video-tools"}


def desktop_programs(host):
    if sys.platform == "darwin" and host == "claude":
        data = Path.home() / "Library/Application Support/Claude/claude-code"
        matches = data.glob("*/*/claude.app/Contents/MacOS/claude")
        yield from sorted(matches, key=lambda p: p.stat().st_mtime, reverse=True)
    if sys.platform == "darwin" and host == "chatgpt":
        for apps in (Path("/Applications"), Path.home() / "Applications"):
            yield apps / "ChatGPT.app/Contents/Resources/codex-cli/bin/codex"
            yield apps / "Codex.app/Contents/Resources/codex"
    if sys.platform == "win32":
        local = Path(os.environ["LOCALAPPDATA"])
        if host == "claude":
            matches = local.glob("Claude-Data/*/claude-code/*/*/claude.exe")
            yield from sorted(matches, key=lambda p: p.stat().st_mtime, reverse=True)
        if host == "chatgpt":
            # The Store app starts its manager from a per-user versioned directory.
            # WindowsApps can report the bundled executable as a file but deny CreateProcess.
            matches = local.glob("OpenAI/Codex/bin/*/codex.exe")
            yield from sorted(matches, key=lambda p: p.stat().st_mtime_ns, reverse=True)
            query = ("Get-AppxPackage | Where-Object { $_.Name -in "
                     "'OpenAI.Codex','OpenAI.ChatGPT','OpenAI.ChatGPT-Desktop' } | "
                     "Select-Object -ExpandProperty InstallLocation")
            result = subprocess.run(["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", query],
                                    capture_output=True, text=True, timeout=30)
            for path in result.stdout.splitlines():
                if path.strip():
                    resources = Path(path.strip()) / "app/resources"
                    yield resources / "codex.exe"
                    yield resources / "codex-cli/bin/codex.exe"


def executable(host):
    name = "claude" if host == "claude" else "codex"
    found = shutil.which(name)
    if host != "chatgpt" and found:
        return found
    for program in desktop_programs(host):
        if program.is_file():
            if host == "chatgpt" and sys.platform == "win32":
                try:
                    check = subprocess.run([str(program), "--version"], capture_output=True, timeout=15)
                except (OSError, subprocess.TimeoutExpired):
                    continue
                if check.returncode:
                    continue
            return str(program)
    if found:
        return found
    raise RuntimeError(f"No {host} plugin manager available in this session.")


def same_source(entry, local):
    ref = (entry.get("marketplaceSource") or {}).get("source")
    ref = ref or entry.get("url") or entry.get("repo") or entry.get("path")
    if local and not ref:
        # Codex on Windows may report a local registration with just name and root.
        ref = entry.get("root")
    if not isinstance(ref, str):
        return False
    if local:
        return Path(ref).is_absolute() and Path(ref).resolve() == ROOT
    return ref.rstrip("/").removesuffix(".git").casefold() in {
        REPO, "https://github.com/" + REPO, "git@github.com:" + REPO,
        "ssh://git@github.com/" + REPO,
    }


def codex_cache():
    home = Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex").expanduser().resolve()
    return home / "plugins/cache/video-tools"


@contextmanager
def keep_running_hooks():
    """Codex prunes older versions on add. Open chats still call their absolute hook paths."""
    root = codex_cache() / "gsd"
    saved = []
    try:
        for version in ("0.1.0", "0.1.1"):
            old = root / version
            manifest = old / ".codex-plugin/plugin.json"
            hooks = old / "hooks/codex.json"
            if not all(p.is_file() and p.resolve() == p for p in (manifest, hooks, old / "tools/hook.py")):
                continue
            info = json.loads(manifest.read_bytes())
            if (info.get("name"), info.get("version")) != ("gsd", version) or b"tools/hook.py" not in hooks.read_bytes():
                continue
            # Keep the original module dependencies too. Stage outside the version store
            # on the same filesystem so the entire tree can be put back in one rename.
            backup = Path(tempfile.mkdtemp(prefix=".gsd-", dir=root.parents[2]))
            try:
                shutil.copytree(old, backup / version, symlinks=True)
            except BaseException:
                shutil.rmtree(backup)
                raise
            saved.append((old, backup))
        yield
    finally:
        for old, backup in saved:
            if not os.path.lexists(old):
                require(root.is_dir() and root.resolve() == root,
                        f"GSD cache moved during upgrade. Previous files saved at {backup}.")
                (backup / old.name).rename(old)
            shutil.rmtree(backup)


def install(product, host, local=False, full=False):
    program = executable(host)
    catalog = CATALOG[host]
    claude = host == "claude"
    source = package(product)
    target = source.name + "@" + catalog
    expected = json.loads((source / ".claude-plugin/plugin.json").read_bytes())["version"]
    with tempfile.TemporaryDirectory(prefix="plugin install ") as work:
        def command(*args, parse=False):
            cmd = [program, "plugin", *args]
            if parse:
                cmd.append("--json")
            result = subprocess.run(cmd, cwd=work, capture_output=True, encoding="utf-8", errors="replace",
                                    stdin=subprocess.DEVNULL, timeout=180)
            if result.returncode:
                raise RuntimeError(f"{host} plugin {' '.join(args[:2])} failed. "
                                   + (result.stderr or result.stdout).strip()[-600:])
            if parse:
                return json.loads(result.stdout)

        def marketplaces():
            data = command("marketplace", "list", parse=True)
            return data if claude else data["marketplaces"]

        def installed():
            data = (command("list", parse=True) if claude else
                    command("list", "--marketplace", catalog, parse=True)["installed"])
            return next((row for row in data if row.get("id" if claude else "pluginId") == target
                         and (not claude or row.get("scope") == "user")), None)

        matches = [e for e in marketplaces() if e.get("name") == catalog]
        # A previous installation can already point at this exact persistent checkout.
        # Refresh the package in place. Never replace the marketplace or its other entries.
        existing_checkout = len(matches) == 1 and same_source(matches[0], True)
        require(existing_checkout or (len(matches) <= 1 and all(same_source(m, local) for m in matches)),
                f"{catalog} is already registered to another source. Existing registration preserved.")
        if not matches:
            command("marketplace", "add", str(ROOT) if local else SOURCE)
            registered = [e for e in marketplaces() if e.get("name") == catalog]
            require(len(registered) == 1 and same_source(registered[0], local),
                    f"Could not verify the {catalog} source.")
        previous = installed()
        old_version = previous and previous.get("version")
        refresh = old_version != expected and matches and not existing_checkout
        if claude:
            if refresh:
                command("marketplace", "update", catalog)
            if old_version != expected:
                command("update" if previous else "install", target)
            if previous and not previous.get("enabled"):
                command("enable", target)
            current = installed()
            require(current and current.get("installPath"), f"No installed location for {target}.")
            path = Path(current["installPath"])
        else:
            path = codex_cache() / source.name / expected
            if old_version == expected and previous.get("enabled") and path.is_dir():
                current = previous
            else:
                with keep_running_hooks() if product == "gsd" and previous else nullcontext():
                    if refresh:
                        command("marketplace", "upgrade", catalog)
                    result = command("add", target, parse=True)
                path = Path(result["installedPath"])
                current = installed()
        require(current and current.get("enabled") and current.get("version") == expected,
                f"{target} is missing, disabled or out of date. Expected {expected}.")
        require(path.is_absolute() and path.is_dir(), "The plugin manager returned an invalid install path.")
        receipt = verify(product, path, full)
        require(receipt["version"] == expected, "The installed files differ from the selected version.")
        return dict(host=host, **receipt, enabled=True, path=str(path))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("product", choices=PRODUCTS)
    parser.add_argument("--host", choices=CATALOG, required=True)
    parser.add_argument("--local", action="store_true", help="Maintainer tests only. Register this checkout.")
    parser.add_argument("--full", action="store_true", help="Run the longer media or worktree tests")
    args = parser.parse_args()
    try:
        print(json.dumps(install(args.product, args.host, args.local, args.full)))
    except (OSError, KeyError, ValueError, RuntimeError, subprocess.SubprocessError) as error:
        sys.exit(f"Installation check stopped. {error}")
