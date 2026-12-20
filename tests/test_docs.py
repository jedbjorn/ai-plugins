"""Public catalog, documentation links, sample output and counters. No network required."""

import contextlib
import io
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import build_site
import site_stats
sys.path.pop(0)


class DocumentationTests(unittest.TestCase):
    def test_prompts_and_compatibility_match_both_catalogs(self):
        packages = list(build_site.packages())
        prompts = re.findall(r"```text\n(.*?)\n```", build_site.read(ROOT / "README.md"), re.S)
        self.assertEqual(prompts, [row[-1] for row in packages])
        for name, *_, prompt in packages:
            with self.subTest(package=name):
                self.assertIn("docs/agent-install.md", prompt)
                self.assertTrue(prompt.startswith("Install "))

    def test_readmes_use_agent_requests(self):
        commands = re.compile(
            r"^```(?:bash|sh|shell|ps1|powershell|cmd|console)|"
            r"(?:^|\x60)(?:\$ |python3? |pip3? |uv run |(?:claude|codex) plugin |/plugin |git (?:clone|pull) |ffmpeg |sudo )",
            re.M)
        for file in [ROOT / "README.md", *(ROOT / "docs").rglob("*README*.md"),
                     *(ROOT / "plugins").rglob("*README*.md")]:
            with self.subTest(file=file.relative_to(ROOT)):
                self.assertNotRegex(build_site.read(file), commands)

    def test_local_links_and_headings(self):
        subjects = [ROOT / "README.md", *(ROOT / "docs").glob("*.md"),
                    *(ROOT / "plugins").rglob("README.md"), *(ROOT / "plugins").rglob("REFERENCE.md")]
        for file in subjects:
            text = re.sub(r"```.*?```", "", build_site.read(file), flags=re.S)
            for url in re.findall(r'\]\(([^)\s]+)\)|(?:src|href)="([^"]+)"', text):
                link = urlsplit(url[0] or url[1])
                if link.scheme or link.netloc:
                    continue
                target = (file.parent / unquote(link.path)).resolve() if link.path else file
                with self.subTest(file=file.relative_to(ROOT), url=link.geturl()):
                    self.assertTrue(target.is_relative_to(ROOT) and target.exists(), target)
                    if link.fragment and target.suffix == ".md":
                        headings = re.findall("^#+ (.*)$", build_site.read(target), re.M)
                        slugs = [re.sub(r"[^\w -]", "", h.lower()).replace(" ", "-") for h in headings]
                        self.assertIn(unquote(link.fragment), slugs)

    def test_homepage_fragments_from_guides(self):
        link = f'href="{build_site.ORIGIN}#gsd"'
        self.assertEqual(re.sub(r'href="([^"]+)"', build_site.site_link, link), 'href="./#gsd"')

    def test_paper_edit_links_only_to_present_sections(self):
        example = ROOT / "docs/examples/video"
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            resolved = folder / "resolved.json"
            output = folder / "review.html"
            notes = folder / "notes.json"
            for plugin in (ROOT / "plugins").glob("*/video-*/tools"):
                def run(tool, *args):
                    subprocess.run([sys.executable, plugin / tool, *args], check=True, stdout=subprocess.PIPE)

                run("cutlist.py", "resolve", example / "transcript.json", example / "paper-edit.json", resolved)
                for optional in (False, True):
                    with self.subTest(plugin=plugin, optional=optional):
                        data = json.loads(build_site.read(example / "notes.json"))
                        if optional:
                            data["facts"] = [{"at": 1, "said": "six", "data": "6", "status": "in the cut"}]
                        notes.write_text(json.dumps(data))
                        flags = ["--overlays", example / "overlays.json"] if optional else []
                        run("paper_edit_html.py", example / "transcript.json", resolved, notes, output, *flags)
                        html = build_site.read(output)
                        self.assertIn("href='#edit'", html)
                        for section in ("broll", "facts"):
                            self.assertEqual(f"href='#{section}'" in html, optional)
                            self.assertEqual(f"id='{section}'" in html, optional)


class CounterTests(unittest.TestCase):
    def test_only_uploaded_zip_assets_of_published_releases(self):
        def release(draft=False, name="plugin.zip", state="uploaded"):
            return {"draft": draft, "assets": [{"name": name, "state": state, "download_count": 3}]}

        pages = [[release(), release(draft=True), release(name="plugin.zip.sha256")],
                 [release(name="other.ZIP"), release(state="starter")]]
        self.assertEqual(site_stats.downloads(pages), 6)

    def test_unavailable_traffic_preserves_original_count_and_date(self):
        old = {"clones": {"count": 42, "sampled": "2022-01-02"}}
        with patch.object(site_stats, "github", side_effect=[OSError(), [[]]]), contextlib.redirect_stderr(io.StringIO()):
            counts = site_stats.refresh(old)
        self.assertEqual(counts["clones"], old["clones"])
        self.assertEqual(counts["downloads"]["count"], 0)


if __name__ == "__main__":
    unittest.main()
