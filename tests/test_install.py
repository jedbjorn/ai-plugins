"""Host selection, marketplace identity and upgrade behavior, without real user settings."""

import json
import os
from pathlib import Path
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
    def test_native_edition_has_all_skills(self):
        for product, count in (("gsd", 3), ("video", 8), ("slides", 6)):
            for windows in (True, False):
                with self.subTest(product=product, windows=windows):
                    plugin = verify_plugins.package(product, windows)
                    self.assertEqual(plugin.name.endswith("-windows"), windows and product != "gsd")
                    skills = list((plugin / "skills").glob("*/SKILL.md"))
                    self.assertEqual(len(skills), count)
                    for skill in skills:
                        text = skill.read_text(encoding="utf-8")
                        self.assertTrue(text.startswith(f"---\nname: {skill.parent.name}\n"), skill)
                        self.assertNotIn("CLAUDE_SKILL_DIR", text)
                        if product != "gsd":
                            self.assertIn("../../runtime.md", text)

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
