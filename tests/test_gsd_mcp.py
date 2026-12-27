"""Verify a real Codex upgrade alongside a working local MCP tool, without a model or a login."""

import asyncio
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from check_codex_layers import CLI, ROOT, query


def serve():
    """A read-only desktop integration with no credentials, files or network calls."""
    for line in sys.stdin:
        request = json.loads(line)
        if "id" not in request:
            continue
        method = request["method"]
        if method == "initialize":
            result = {"protocolVersion": request["params"]["protocolVersion"], "capabilities": {"tools": {}},
                      "serverInfo": {"name": "local-design-fixture", "version": "1.0.0"}}
        elif method == "tools/list":
            result = {"tools": [{"name": "list_designs", "description": "List sample designs",
                                 "inputSchema": {"type": "object", "properties": {}}}]}
        elif method == "tools/call":
            result = {"content": [{"type": "text", "text": "Sample deck"}]}
        else:
            result = {}
        print(json.dumps({"jsonrpc": "2.0", "id": request["id"], "result": result}), flush=True)


@unittest.skipUnless(CLI, "requires a local Codex plugin manager")
class ExistingProfile(unittest.TestCase):
    def test_existing_mcp_and_plugin_survive_a_gsd_upgrade(self):
        with tempfile.TemporaryDirectory(prefix="GSD compatibility ") as work:
            user = Path(work).resolve()
            home = user / "active profile"
            project = user / "day job"
            checkout = user / "marketplace"
            for folder in (home, project, checkout / "scripts", checkout / "tests"):
                folder.mkdir(parents=True)
            env = {k: os.environ[k] for k in ("PATH", "SystemRoot", "WINDIR", "PATHEXT", "COMSPEC",
                                              "SYSTEMROOT", "LANG") if k in os.environ}
            env.update(HOME=str(user), USERPROFILE=str(user), CODEX_HOME=str(home), PYTHONUTF8="1",
                       TEMP=str(user), TMP=str(user), TMPDIR=str(user), XDG_CONFIG_HOME=str(user / ".config"),
                       APPDATA=str(user / "roaming"), LOCALAPPDATA=str(user / "local"))
            config = home / "config.toml"
            config.write_text('# Keep these choices and comments.\n'
                              'approval_policy = "on-request"\nsandbox_mode = "workspace-write"\n\n'
                              '[mcp_servers.design]\ncommand = ' + json.dumps(sys.executable) +
                              '\nargs = ' + json.dumps(["-B", str(Path(__file__).resolve()), "--mcp-fixture"]) +
                              '\nenabled = true\n', encoding="utf-8")
            for name in ("scripts/install.py", "scripts/verify_plugins.py", "tests/test_gsd_portable.py"):
                shutil.copyfile(ROOT / name, checkout / name)
            catalog = checkout / ".agents/plugins/marketplace.json"
            catalog.parent.mkdir(parents=True)
            marketplace = json.loads((ROOT / ".agents/plugins/marketplace.json").read_bytes())
            gsd, = [p for p in marketplace["plugins"] if p["name"] == "gsd"]
            other = dict(gsd, name="desk", source=dict(source="local", path="./plugins/desk"))
            catalog.write_text(json.dumps(dict(marketplace, plugins=[gsd, other])), encoding="utf-8")
            for name in ("desk", "gsd"):
                package = checkout / "plugins" / name
                manifest = package / ".codex-plugin/plugin.json"
                skill = package / "skills/demo/SKILL.md"
                manifest.parent.mkdir(parents=True)
                skill.parent.mkdir(parents=True)
                manifest.write_text(json.dumps(dict(name=name, version="0.1.0", skills="./skills/",
                                                    description="Existing package")), encoding="utf-8")
                skill.write_text("---\nname: demo\ndescription: Check tool availability.\n---\nTest.\n",
                                 encoding="utf-8")
            old = checkout / "plugins/gsd"
            (old / "tools").mkdir()
            (old / "tools/hook.py").write_text('print(\'{"active": true}\')\n', encoding="utf-8")
            (old / "hooks").mkdir()
            hook = {"type": "command", "command": 'python3 -IB "${PLUGIN_ROOT}/tools/hook.py" codex'}
            (old / "hooks/codex.json").write_text(json.dumps({
                "hooks": {"PreToolUse": [{"hooks": [hook]}]}}), encoding="utf-8")
            manifest = old / ".codex-plugin/plugin.json"
            manifest.write_text(json.dumps(dict(json.loads(manifest.read_bytes()), hooks="./hooks/codex.json")),
                                encoding="utf-8")

            def command(*args):
                run = subprocess.run(args, cwd=project, env=env, capture_output=True, timeout=90,
                                     encoding="utf-8", errors="replace")
                self.assertEqual(run.returncode, 0, (args, run.stderr[-650:]))
                return json.loads(run.stdout)

            def inventory():
                request = query(CLI, str(project), env, "mcpServerStatus/list", {"serverName": "design"})
                data = asyncio.run(asyncio.wait_for(request, timeout=30))["data"]
                server, = [s for s in data if s["name"] == "design"]
                self.assertIn("list_designs", server["tools"])
                request = query(CLI, str(project), env, "skills/list", {"cwds": [str(project)], "forceReload": True})
                row, = asyncio.run(asyncio.wait_for(request, timeout=30))["data"]
                self.assertFalse(row["errors"])
                return {s["name"] for s in row["skills"] if s["enabled"] and
                        s.get("pluginId") in ("desk@video-tools", "gsd@video-tools")}

            command(CLI, "plugin", "marketplace", "add", checkout, "--json")
            command(CLI, "plugin", "add", "desk@video-tools", "--json")
            legacy = Path(command(CLI, "plugin", "add", "gsd@video-tools", "--json")["installedPath"])

            def pinned_files():
                return {f.relative_to(legacy): f.read_bytes() for f in legacy.rglob("*") if f.is_file()}

            pinned = pinned_files()
            pinned_hook = legacy / "tools/hook.py"
            self.assertTrue(command(sys.executable, "-IB", pinned_hook, "codex")["active"])
            self.assertEqual(inventory(), {"desk:demo", "gsd:demo"})
            before = config.read_bytes()
            (checkout / "plugins/gsd").rename(user / "previous")
            shutil.copytree(ROOT / "plugins/gsd", checkout / "plugins/gsd")
            for _ in range(2):  # An update followed by an ordinary repeat of the same request.
                receipt = command(sys.executable, "-B", checkout / "scripts/install.py", "gsd", "--host", "codex")
                self.assertTrue(receipt["enabled"])
                self.assertNotEqual(receipt["version"], "0.1.0")
                # Open conversations still invoke the hook by its absolute original path.
                self.assertTrue(command(sys.executable, "-IB", pinned_hook, "codex")["active"])
                self.assertEqual(pinned_files(), pinned)
                self.assertEqual(config.read_bytes(), before)
                self.assertFalse((home / "agents/gsd-reader.toml").exists())
                self.assertEqual(inventory(), {
                    "desk:demo", "gsd:coordinator", "gsd:planning", "gsd:implementation",
                    "gsd:review", "gsd:repair", "gsd:checkpoint", "gsd:project-guidance",
                })


if __name__ == "__main__":
    if "--mcp-fixture" in sys.argv:
        serve()
    else:
        unittest.main()
