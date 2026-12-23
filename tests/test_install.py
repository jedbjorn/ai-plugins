"""Host selection, marketplace identity and upgrade behavior, without real user settings."""

import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import install
import verify_plugins
sys.path.pop(0)


class Installation(unittest.TestCase):
    def setUp(self):
        profile = tempfile.TemporaryDirectory(prefix="isolated installer ")
        self.addCleanup(profile.cleanup)
        env = patch.dict(os.environ, CODEX_HOME=profile.name, CLAUDE_CONFIG_DIR=profile.name)
        env.start()
        self.addCleanup(env.stop)

    def test_native_edition_has_all_skills(self):
        for product, count in (("gsd", 3), ("video", 8), ("slides", 6), ("a-lotta", 1), ("wtf", 1), ("state", 1)):
            for windows in (True, False):
                with self.subTest(product=product, windows=windows):
                    plugin = verify_plugins.package(product, windows)
                    self.assertEqual(plugin.name.endswith("-windows"), windows and product not in verify_plugins.PORTABLE)
                    skills = list((plugin / "skills").glob("*/SKILL.md"))
                    self.assertEqual(len(skills), count)
                    for skill in skills:
                        text = skill.read_text(encoding="utf-8")
                        self.assertTrue(text.startswith(f"---\nname: {skill.parent.name}\n"), skill)
                        self.assertNotIn("CLAUDE_SKILL_DIR", text)
                        if product not in verify_plugins.PORTABLE:
                            self.assertIn("../../runtime.md", text)

    def test_install_reference_has_one_exact_command_per_host_and_product(self):
        guide = (ROOT / "docs/agent-install.md").read_text(encoding="utf-8")
        for host in install.CATALOG:
            for product in verify_plugins.PRODUCTS:
                self.assertEqual(guide.count(f"`python3 scripts/install.py {product} --host {host}`"), 1)

    def test_both_video_editions_defer_canva(self):
        catalog = json.loads((ROOT / ".agents/plugins/marketplace.json").read_bytes())
        editions = [p for p in catalog["plugins"] if p["name"].startswith("video-pipeline")]
        self.assertEqual(len(editions), 2)
        for entry in editions:
            path = ROOT / entry["source"]["path"]
            self.assertEqual(entry["policy"]["authentication"], "ON_USE")
            claude = json.loads((path / ".claude-plugin/plugin.json").read_bytes())
            self.assertEqual(claude["mcpServers"]["canva"]["url"], "https://mcp.canva.com/mcp")
            codex = json.loads((path / ".codex-plugin/plugin.json").read_bytes())
            app = json.loads((path / codex["apps"]).read_bytes())
            self.assertTrue(app["apps"]["canva"]["id"].startswith("connector_"))
        for name in ("tools/thumbnail_set.py", ".app.json"):
            self.assertEqual((verify_plugins.package("video", True) / name).read_bytes(),
                             (verify_plugins.package("video", False) / name).read_bytes())

    def test_source_forms_and_windows_root_only(self):
        for entry in ({"repo": "jedbjorn/ai-plugins"}, {"url": install.SOURCE},
                      {"url": "git@github.com:jedbjorn/ai-plugins.git"},
                      {"marketplaceSource": {"source": "https://github.com/jedbjorn/ai-plugins/"}}):
            self.assertTrue(install.same_source(entry, False))
            self.assertFalse(install.same_source(entry, True))
        for field in ("root", "path"):
            self.assertTrue(install.same_source({field: str(ROOT)}, True))
            self.assertFalse(install.same_source({field: str(ROOT)}, False))
        for entry in ({}, {"path": "."}, {"url": install.SOURCE + "-fork", "root": str(ROOT)},
                      {"marketplaceSource": {"source": "unrelated/repo"}, "path": str(ROOT)}):
            self.assertFalse(install.same_source(entry, True))
            self.assertFalse(install.same_source(entry, False))

    def test_conflicting_registration_is_never_replaced(self):
        for host, catalog in install.CATALOG.items():
            other = [{"name": catalog, "url": "https://example.org/other.git"}]
            response = other if host == "claude" else {"marketplaces": other}
            result = subprocess.CompletedProcess([], 0, stdout=json.dumps(response))
            with patch.object(install, "executable", return_value=host), \
                    patch.object(subprocess, "run", return_value=result) as manager:
                with self.assertRaisesRegex(RuntimeError, "preserved"):
                    install.install("gsd", host)
                self.assertEqual(manager.call_count, 1)
                self.assertEqual(manager.call_args.args[0][1:], ["plugin", "marketplace", "list", "--json"])

    def test_existing_checkout_upgrade_preserves_the_marketplace(self):
        plugin = ROOT / "plugins/gsd"
        version = json.loads((plugin / ".codex-plugin/plugin.json").read_bytes())["version"]
        for host, catalog in install.CATALOG.items():
            target = "gsd@" + catalog
            old = {"scope": "user", "enabled": True, "version": "0.1.0", "installPath": str(plugin)}
            new = dict(old, version=version)
            if host == "claude":
                market = [{"name": catalog, "path": str(ROOT)}]
                results = [market, [dict(old, id=target)], None, [dict(new, id=target)]]
            else:
                market = {"marketplaces": [{"name": catalog, "root": str(ROOT)}]}
                results = [market, {"installed": [dict(old, pluginId=target)]},
                           {"installedPath": str(plugin)}, {"installed": [dict(new, pluginId=target)]}]
            with self.subTest(host=host), patch.object(install, "executable", return_value=host), \
                    patch.object(subprocess, "run", side_effect=[
                        subprocess.CompletedProcess([], 0, stdout=json.dumps(r)) for r in results]) as manager, \
                    patch.object(install, "verify", return_value=dict(version=version, package="gsd")):
                self.assertEqual(install.install("gsd", host)["version"], version)
                self.assertEqual([call.args[0][2] for call in manager.call_args_list],
                                 ["marketplace", "list", "update" if host == "claude" else "add", "list"])

    def test_repeat_install_reuses_enabled_codex_package(self):
        for host in ("codex", "chatgpt"):
            for product in verify_plugins.PRODUCTS:
                plugin = verify_plugins.package(product)
                version = json.loads((plugin / ".codex-plugin/plugin.json").read_bytes())["version"]
                path = install.codex_cache() / plugin.name / version
                path.mkdir(parents=True, exist_ok=True)
                previous = dict(pluginId=plugin.name + "@video-tools", version=version, enabled=True)
                market = {"marketplaces": [{"name": "video-tools", "url": install.SOURCE}]}
                with self.subTest(host=host, product=product), patch.object(install, "executable", return_value=host), \
                        patch.object(subprocess, "run", side_effect=[
                            subprocess.CompletedProcess([], 0, stdout=json.dumps(r))
                            for r in (market, {"installed": [previous]})]) as manager, \
                        patch.object(install, "verify", return_value=dict(version=version)) as verify:
                    install.install(product, host)
                    verify.assert_called_once_with(product, path, False)
                    self.assertEqual(manager.call_count, 2)

    def test_failed_upgrade_keeps_only_the_previous_gsd_hook_and_never_overwrites_a_replacement(self):
        root = install.codex_cache() / "gsd"
        for version in ("0.1.0", "0.1.1", "0.2.0", "unrelated"):
            path = root / version
            for folder in ("tools", ".codex-plugin", "hooks"):
                (path / folder).mkdir(parents=True)
            (path / ".codex-plugin/plugin.json").write_text(json.dumps(dict(name="gsd", version=version)))
            (path / "tools/hook.py").write_bytes(b"previous")
            (path / "hooks/codex.json").write_bytes(b'{"command": "tools/hook.py"}')

        with self.assertRaisesRegex(RuntimeError, "manager failure"):
            with install.keep_running_hooks():
                shutil.rmtree(root)
                (root / "0.1.1/tools").mkdir(parents=True)
                (root / "0.1.1/tools/hook.py").write_bytes(b"replacement")
                raise RuntimeError("manager failure")
        self.assertEqual((root / "0.1.0/tools/hook.py").read_bytes(), b"previous")
        self.assertEqual((root / "0.1.1/tools/hook.py").read_bytes(), b"replacement")
        self.assertEqual({p.name for p in root.iterdir()}, {"0.1.0", "0.1.1"})
        self.assertFalse(list((Path(os.environ["CODEX_HOME"]) / "plugins").glob(".gsd-*")))

    def test_chatgpt_prefers_its_own_manager(self):
        with tempfile.TemporaryDirectory() as work:
            binary = Path(work) / "desktop manager"
            binary.touch()
            with patch.object(install.shutil, "which", return_value="standalone"), \
                    patch.object(install.subprocess, "run", return_value=subprocess.CompletedProcess([], 0)), \
                    patch.object(install, "desktop_programs", return_value=[binary]):
                self.assertEqual(install.executable("chatgpt"), str(binary))
                self.assertEqual(install.executable("codex"), "standalone")

    def test_windows_chatgpt_uses_launched_runtime_before_store_package(self):
        with tempfile.TemporaryDirectory() as work:
            root = Path(work) / "OpenAI/Codex/bin"
            previous, active = (root / name / "codex.exe" for name in ("first", "second"))
            for path in (previous, active):
                path.parent.mkdir(parents=True)
                path.touch()
            os.utime(previous, (100, 100))
            with patch.object(install.sys, "platform", "win32"), patch.dict(os.environ, LOCALAPPDATA=work), \
                    patch.object(install.shutil, "which", return_value=None), \
                    patch.object(install.subprocess, "run", return_value=subprocess.CompletedProcess([], 0)) as run:
                self.assertEqual(install.executable("chatgpt"), str(active))
                run.assert_called_once_with([str(active), "--version"], capture_output=True, timeout=15)

    def test_inaccessible_windowsapps_copy_does_not_hide_a_working_cli(self):
        with tempfile.TemporaryDirectory() as work:
            store = Path(work) / "codex.exe"
            store.touch()
            with patch.object(install.sys, "platform", "win32"), \
                    patch.object(install.shutil, "which", return_value="standalone"), \
                    patch.object(install, "desktop_programs", return_value=[store]), \
                    patch.object(install.subprocess, "run", side_effect=PermissionError):
                self.assertEqual(install.executable("chatgpt"), "standalone")

    def test_incomplete_or_disabled_install_is_not_a_pass(self):
        target = "gsd@ai-plugins"
        market = [{"name": "ai-plugins", "url": install.SOURCE}]
        previous = [{"id": target, "version": "0.1.1", "scope": "user", "enabled": False,
                     "installPath": str(verify_plugins.package("gsd"))}]
        results = [market, previous, None, None, None, previous]
        with patch.object(install, "executable", return_value="claude"), \
                patch.object(subprocess, "run", side_effect=[
                    subprocess.CompletedProcess([], 0, stdout=json.dumps(r)) for r in results]) as manager, \
                patch.object(install, "verify") as verify:
            with self.assertRaisesRegex(RuntimeError, "disabled or out of date"):
                install.install("gsd", "claude")
            self.assertEqual([call.args[0][2:] for call in manager.call_args_list[2:5]], [
                ["marketplace", "update", "ai-plugins"], ["update", target], ["enable", target]])
            verify.assert_not_called()


if __name__ == "__main__":
    unittest.main()
