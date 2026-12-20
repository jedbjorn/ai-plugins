"""Opt-in local parity check with the installed Codex CLI. No model or account needed."""

import asyncio
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
CLI = shutil.which("codex")
sys.path.insert(0, str(ROOT / "scripts"))
from prepare_guarded import prepare
sys.path.pop(0)


async def query(program, cwd, env, method, params):
    proc = await asyncio.create_subprocess_exec(
        program, "app-server", "--stdio", env=env, cwd=cwd,
        stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.DEVNULL,
        limit=2**20)

    async def send(method, params, number=None):
        data = {"method": method, "params": params}
        if number:
            data["id"] = number
        proc.stdin.write((json.dumps(data) + "\n").encode())
        await proc.stdin.drain()
        if number:
            while line := await proc.stdout.readline():
                reply = json.loads(line)
                if reply.get("id") == number:
                    if "error" in reply:
                        raise RuntimeError(reply["error"])
                    return reply["result"]
            raise RuntimeError("The Codex app server stopped before sending a result.")

    try:
        await send("initialize", {"clientInfo": {"name": "gsd-check", "version": "1"},
                                 "capabilities": {"experimentalApi": True}}, 1)
        await send("initialized", {})
        return await send(method, params, 2)
    finally:
        try:
            await asyncio.wait_for(proc.communicate(), timeout=3)
        except asyncio.TimeoutError:
            proc.kill()
            await proc.communicate()


def main(user):
    default, home = user / ".codex", user / ".codex-gsd"
    repo = user / "Repos" / "test project"
    cwd = repo / "src"
    for folder in (home / "agents", default / "agents", repo.parent / ".codex",
                   repo / ".codex", cwd / ".codex"):
        folder.mkdir(parents=True, exist_ok=True)
    env = dict(PATH=os.environ["PATH"], HOME=str(user), CODEX_HOME=str(home), LANG="C.UTF-8")
    subprocess.run(["git", "init", "-q", repo], check=True, env=env)
    source = user / "protected marketplace"
    prepare(source)
    for args in (["marketplace", "add", str(source)], ["add", "gsd@gsd-guarded"]):
        result = subprocess.run([CLI, "plugin", *args, "--json"], env=env, cwd=cwd, check=True,
                                capture_output=True, timeout=30)
    installed = Path(json.loads(result.stdout)["installedPath"])
    sys.path.insert(0, str(installed / "tools"))
    from gsdlib import codex_config, files, host
    assert files.PLUGIN == installed
    for role in ("implementation", "review"):
        assert host.role_body(role, "codex") == host.role_body(role, "claude")
    for folder in (home, default):
        shutil.copyfile(installed / "native/gsd-reader.toml", folder / "agents/gsd-reader.toml")
    user_config = home / "config.toml"
    initial = user_config.read_text()
    server = "[mcp_servers.%s]\ncommand='/usr/bin/false'\n"
    (default / "config.toml").write_text(server % "inactive")
    (repo.parent / ".codex/config.toml").write_text(server % "parent")
    trust = f"[projects.'{repo}']\ntrust_level='trusted'\n"

    def check(label):
        request = query(CLI, cwd, env, "config/read", {"cwd": str(cwd), "includeLayers": True})
        actual = asyncio.run(asyncio.wait_for(request, timeout=15))
        active = [Path(layer["name"]["dotCodexFolder"]) for layer in reversed(actual["layers"])
                  if not layer.get("disabledReason") and layer["name"]["type"] == "project"]
        ours = [p.parent for p, _ in codex_config.layers(home, cwd, None) if p.parent.name == ".codex"]
        assert active == ours, (label, active, ours)
        enabled = any(s.get("enabled", True) for s in actual["config"].get("mcp_servers", {}).values())
        try:
            assert codex_config.reader(home, cwd, ())
        except files.Blocked as exc:
            assert enabled and "MCP" in str(exc), (label, exc)
        else:
            assert not enabled, label
        print(label, "matched", len(active), "active project folders", "blocked" if enabled else "allowed")

    user_config.write_text(initial + trust)
    check("custom home with duplicate and MCP")
    (default / "agents/gsd-reader.toml").rename(default / "reader.off")
    check("custom home with MCP only")
    nested = cwd / ".codex/config.toml"
    nested.write_text(server % "nested")
    check("trusted nested server")
    user_config.write_text(initial + trust + f"[projects.'{cwd}']\ntrust_level='untrusted'\n")
    check("explicitly untrusted child")
    user_config.write_text(initial)
    check("no trust")
    user_config.write_text("project_root_markers=[]\n" + initial + trust)
    check("cwd only with inherited Git trust")
    user_config.write_text(initial + trust + server % "nested" + "enabled=false\n")
    check("disabled server with nested settings")
    nested.write_text("[mcp_servers.nested]\nenabled=true\n")
    check("explicitly re-enabled")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as work:
        main(Path(work).resolve())
