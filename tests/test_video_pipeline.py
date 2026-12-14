"""Offline checks for the shared plugin and Canva import package."""

import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
PLUGIN = ROOT / 'plugins/arch-linux/video-pipeline'


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


class PluginTests(unittest.TestCase):
    def test_shared_source(self):
        for file in ('.claude-plugin/marketplace.json', '.agents/plugins/marketplace.json'):
            entries = read(ROOT / file)['plugins']
            source, = [e['source'] for e in entries if e['name'] == PLUGIN.name]
            path = source if isinstance(source, str) else source['path']
            self.assertTrue((ROOT / path).samefile(PLUGIN))
        claude = read(PLUGIN / '.claude-plugin/plugin.json')
        codex = read(PLUGIN / '.codex-plugin/plugin.json')
        # A portable root manifest takes precedence over Codex's app declaration.
        self.assertFalse((PLUGIN / 'plugin.json').exists())
        portable = read(ROOT / 'packaging/video-pipeline/plugin.json')
        for manifest in (claude, codex, portable):
            self.assertEqual(manifest['name'], PLUGIN.name)
            self.assertEqual(manifest['version'], claude['version'])
        self.assertEqual(claude['mcpServers']['canva'], {'type': 'http', 'url': 'https://mcp.canva.com/mcp'})
        self.assertEqual(codex['apps'], portable['extensions']['com.openai']['apps'])
        self.assertEqual(codex['interface'], portable['extensions']['com.openai']['interface'])
        self.assertTrue(read(PLUGIN / codex['apps'])['apps']['canva']['id'].startswith('connector_'))
        skills = PLUGIN / codex['skills']
        self.assertTrue(skills.samefile(PLUGIN / 'skills'))
        for name in ('setup', 'audio', 'draft', 'redact', 'clips', 'headshot', 'thumbnails', 'publish'):
            doc = (skills / name / 'SKILL.md').read_text(encoding='utf-8')
            self.assertTrue(doc.startswith(f'---\nname: {name}\n'))
            self.assertIn('../../runtime.md', doc)
            self.assertNotIn('CLAUDE_SKILL_DIR', doc)


class ThumbnailTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix='video pipeline ')
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.brand = self.root / 'brand.json'
        shutil.copyfile(PLUGIN / 'templates/brand/brand.json', self.brand)
        folder = self.root / 'thumbnail-templates'
        folder.mkdir()
        self.layer = dict(slot='line', text='Sample', font='body', size=48, x=20, y=20,
                          w=900, color='#ffffff', italic=False, bold=True, k=0)
        layout = dict(title='Demo', bg='#000000', layers=[self.layer])
        (folder / 'layouts.json').write_text(json.dumps({'simple': layout}))
        self.page = dict(layout='simple', title='A & B', fields={'line': 'One < Two'})

    def render(self, pages):
        spec = self.root / 'episode.json'
        spec.write_text(json.dumps(pages))
        return subprocess.run([sys.executable, '-B', PLUGIN / 'tools/thumbnail_set.py',
                               self.brand, self.root / 'proofs', '--episode', spec, '--zip-only'],
                              capture_output=True, text=True)

    def test_editable_pages(self):
        result = self.render([self.page, dict(self.page, title='Second', fields={'line': 'More'})])
        self.assertEqual(result.returncode, 0, result.stderr)
        with ZipFile(self.root / 'proofs/canva.zip') as archive:
            self.assertEqual(archive.namelist(), ['index.html'])
            html = archive.read('index.html').decode()
            self.assertEqual(html.count('data-document-role="page"'), 2)
            self.assertLess(html.index('A &amp; B'), html.index('Second'))
            self.assertIn('One &lt; Two', html)
            for private in (str(self.root), 'Sample', 'Demo'):
                self.assertNotIn(private, html)
        self.assertNotEqual(self.render([self.page]).returncode, 0)

    def test_invalid_page_leaves_no_package(self):
        for change in (dict(fields={}), dict(title=''), dict(layers=[dict(self.layer, y=670)])):
            with self.subTest(change=change):
                result = self.render([self.page, dict(self.page, **change)])
                self.assertEqual(result.returncode, 2, result.stderr)
                self.assertFalse((self.root / 'proofs').exists())
