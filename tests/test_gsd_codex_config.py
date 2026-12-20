"""Issue #3. Only effective local Codex layers can affect the protected reader."""

import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

PLUGIN = Path(__file__).resolve().parents[1] / "plugins/gsd"
sys.path.insert(0, str(PLUGIN / "tools"))
from gsdlib import codex_config, files, host
sys.path.pop(0)

SERVER = "[mcp_servers.files]\ncommand='/usr/bin/false'\n"
BUNDLED = PLUGIN / "native/gsd-reader.toml"


class CodexHome(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        user = Path(temp.name).resolve()
        self.home, self.default = user / ".codex-gsd", user / ".codex"
        self.root = user / "Repos" / "test project"
        self.cwd = self.root / "src"
        self.local = self.root / ".codex"
        self.installed = self.home / "agents" / BUNDLED.name
        self.system = user / "system"
        for path in (self.installed.parent, self.default / "agents", self.root / ".git",
                     self.cwd / ".codex", self.local, self.system):
            path.mkdir(parents=True, exist_ok=True)
        (self.root / ".git/HEAD").write_text("ref: refs/heads/main\n")
        shutil.copyfile(BUNDLED, self.installed)
        self.installed.chmod(0o600)
        self.config = self.home / "config.toml"
        self.trust = f"[projects.'{self.root}']\ntrust_level='trusted'\n"
        self.config.write_text(self.trust)
        self.enterContext(patch.object(codex_config, "SYSTEM", self.system))
        self.enterContext(patch.dict(os.environ, HOME=str(user), CODEX_HOME=str(self.home),
                                     PLUGIN_DATA=str(self.home / "data")))
        self.transcript = self.home / "turn.jsonl"
        self.event = dict(session_id="test", turn_id="current", transcript_path=str(self.transcript),
                          cwd=str(self.cwd))
        fs = {"type": "restricted", "entries": [{"access": "read"}, {"access": "write",
              "path": {"type": "path", "path": str(self.cwd)}}]}
        self.context = dict(turn_id="current", cwd=str(self.cwd), approval_policy="never",
                            sandbox_policy={"type": "workspace-write"},
                            permission_profile=dict(network="restricted", file_system=fs))

    def check(self, *args):
        self.transcript.write_text(json.dumps({"type": "session_meta", "payload": {"id": "test"}}) +
                                   "\n" + json.dumps({"type": "turn_context", "payload": self.context}) + "\n")
        result = host.codex_profile(self.event, argv=args)
        self.assertEqual(result, {"ordinary_file_edits": True, "agent_type": "gsd-reader"})

    def blocked(self, path, *args):
        with self.assertRaises(files.Blocked) as error:
            self.check(*args)
        self.assertIn(str(path), str(error.exception))
        self.assertNotIn("sensitive-value", str(error.exception))

    def test_issue_3_inactive_duplicate_then_inactive_mcp_alone(self):
        duplicate = self.default / "agents" / BUNDLED.name
        shutil.copyfile(BUNDLED, duplicate)
        config = self.default / "config.toml"
        config.write_text(SERVER)
        self.check()
        duplicate.rename(duplicate.with_suffix(".off"))
        self.check()
        self.assertEqual(config.read_text(), SERVER)
        self.installed.unlink()
        self.blocked(self.installed)

    def test_default_home_when_unset_or_empty_is_active(self):
        shutil.copyfile(BUNDLED, self.default / "agents" / BUNDLED.name)
        config = self.default / "config.toml"
        config.write_text(SERVER)
        del os.environ["CODEX_HOME"]
        self.blocked(config)
        os.environ["CODEX_HOME"] = ""
        self.blocked(config)

    def test_every_active_duplicate_counts_even_with_the_same_bytes(self):
        for folder in (self.home, self.local, self.cwd / ".codex", self.system):
            with self.subTest(folder=folder):
                other = folder / "agents/nested/reader.toml"
                other.parent.mkdir(parents=True)
                shutil.copyfile(BUNDLED, other)
                self.blocked(other)
                other.write_text("name = ' gsd-reader '\n")
                self.blocked(other)
                other.unlink()

    def test_declared_roles_and_references(self):
        config = self.local / "config.toml"
        config.write_text("[agents.gsd-reader]\ndescription='other'\n")
        self.blocked(config)
        config.write_text("[agents.other]\nconfig_file='../external.toml'\n")
        external = self.root / "external.toml"
        shutil.copyfile(BUNDLED, external)
        self.blocked(external)

    def test_untrusted_or_redirected_reader_does_not_fall_back_to_read_only(self):
        self.context["sandbox_policy"]["type"] = "read-only"
        self.context["permission_profile"]["file_system"]["entries"].pop()
        self.installed.write_text("name='gsd-reader'\n")
        self.blocked(self.installed)
        shutil.copyfile(BUNDLED, self.installed)
        self.installed.chmod(0o666)
        self.blocked(self.installed)
        self.installed.chmod(0o600)
        self.installed.unlink()
        self.installed.symlink_to(BUNDLED)
        self.blocked(self.installed)

    def test_only_trusted_layers_between_marker_and_cwd_apply(self):
        parent = self.root.parent / ".codex"
        parent.mkdir()
        (parent / "config.toml").write_text(SERVER)
        self.config.write_text(self.trust + f"[projects.'{self.root.parent}']\ntrust_level='trusted'\n")
        self.check()
        nested = self.cwd / ".codex/config.toml"
        nested.write_text(SERVER)
        self.blocked(nested)
        self.config.write_text(self.trust + f"[projects.'{self.cwd}']\ntrust_level='untrusted'\n")
        self.check()
        self.config.write_text("")
        (self.local / "config.toml").write_text(self.trust + SERVER)
        self.check()
        self.config.write_text(self.trust)
        self.blocked(self.local / "config.toml")

    def test_no_root_falls_back_to_cwd_and_custom_markers_override_git(self):
        config = self.local / "config.toml"
        config.write_text(SERVER)
        (self.root / ".git/HEAD").unlink()
        self.check()
        (self.root / "project.yaml").touch()
        self.config.write_text("project_root_markers=['project.yaml']\n" + self.trust)
        self.blocked(config)
        self.config.write_text("project_root_markers=[]\n" + self.trust)
        self.check()

    @unittest.skipUnless(shutil.which("git"), "needs Git")
    def test_linked_checkout_inherits_main_repo_trust(self):
        main = self.root.parent / "main"
        def git(*args):
            subprocess.run(["git", "-c", "user.name=Test", "-c", "user.email=test@example.invalid",
                            *args], cwd=self.root.parent, check=True, capture_output=True)
        git("init", str(main))
        git("-C", str(main), "commit", "--allow-empty", "-m", "baseline")
        git("-C", str(main), "worktree", "add", "--detach", "linked")
        linked = main / "linked"
        (linked / ".codex").mkdir()
        path = linked / ".codex/config.toml"
        path.write_text(SERVER)
        self.event["cwd"] = self.context["cwd"] = str(linked)
        self.config.write_text(f"[projects.'{main}']\ntrust_level='trusted'\n")
        self.blocked(path)
        self.config.write_text(self.config.read_text() + f"[projects.'{linked}']\ntrust_level='untrusted'\n")
        self.check()

    def test_server_fields_merge_and_report_the_enabling_file(self):
        self.config.write_text(self.trust + SERVER + "enabled=false\n")
        project = self.local / "config.toml"
        project.write_text("[mcp_servers.files]\nargs=['sensitive-value']\n")
        self.check()
        nested = self.cwd / ".codex/config.toml"
        nested.write_text("[mcp_servers.files]\nenabled=true\n")
        self.blocked(nested)
        self.config.write_text(self.trust + SERVER)
        nested.write_text("[mcp_servers.files]\nenabled=false\n")
        self.check()
        nested.write_text("[mcp_servers.files]\nenabled='false'\n")
        self.blocked(nested)

    def test_system_and_selected_profile_layers_only(self):
        extra = self.home / "dev.config.toml"
        extra.write_text(SERVER)
        self.check()
        self.blocked(extra, "--profile", "dev")
        self.blocked(extra, "-pdev")
        system = self.system / "config.toml"
        system.write_text(SERVER)
        self.blocked(system)
        self.config.write_text(self.trust + SERVER + "enabled=false\n")
        self.check()

    def test_ambiguous_runtime_config_and_changed_cwd_fail_closed(self):
        self.blocked("override", "-c", "mcp_servers.files.command='sensitive-value'")
        self.blocked("override", "--config=projects.sensitive-value.trust_level='trusted'")
        self.check("-c", "model_reasoning_effort='low'")
        self.event["cwd"] = str(self.root)
        self.blocked("folders differ")

    def test_bad_toml_only_matters_in_active_files(self):
        bad = self.local / "config.toml"
        bad.write_text("sensitive-value='")
        self.blocked(bad)
        self.config.write_text("")
        self.check()
