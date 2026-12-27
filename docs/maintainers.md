# Maintainer guide

The two catalogs point at the same plugin folders. Each folder must stand on its own when a
host installs it. Keep the skills, tools, templates and host metadata together.

## Catalogs and documentation

| Source | What it controls |
| --- | --- |
| [Claude Code marketplace](../.claude-plugin/marketplace.json) | Eight packages under the ai-plugins catalog |
| [Codex marketplace](../.agents/plugins/marketplace.json) | All eight packages under video-tools in ChatGPT and Codex |
| [Main README](../README.md#find-your-plugin) | Compatibility, package order and install requests on GitHub |
| [Guide sources](README.md) | Markdown shared by GitHub and the Pages reading view |
| [Site templates](site) and [assets](assets) | Marketing page, guides, illustrations and share images |

Keep a single plain-language install request in the first text block of each plugin README.
Use one request per product, identical in both editions and in the main README. The site reads those requests and the compatibility
table, checks package names against the catalogs and reads versions from the manifests.
Use the [agent installation reference](agent-install.md) for executable installation steps.
Keep terminal instructions out of READMEs.

To refresh the cover art, open [the cover template](site/cover.html) from a local checkout
in Chromium. Capture the page at 1440 × 440 for [the banner](assets/banner.png) and
1200 × 630 for [the social preview](assets/social.png) at a device scale of 1.

## Test the plugins

From the repository root, use Python 3.11 or later on Linux. For full coverage install Git,
FFmpeg, librsvg, Tesseract with English data, DejaVu Sans and the POSIX ACL utilities.
The [redaction test](../tests/test_video_ocr.py) copies only the English model to reproduce a
minimal install, then reads both the source and the actual masked video.
Use the Arch Linux FFmpeg package with its
matching ffprobe to reproduce the media tests. Ubuntu 24.04's FFmpeg 6.1 produced a different
loudness reading on the short overlay fixture. Tests that require unavailable system programs may be skipped.
Media processing in a real project has additional [video](video.md) and
[presentation](presentations.md) requirements.

```sh
python3 -m unittest discover -s tests
```

[Historical checks](../tests/gsd-host-checks.md) cover the retired 0.1 hooks. Keep those
fixtures out of both catalogs and out of the shipped plugin.
With Codex on the path, the [upgrade test](../tests/test_gsd_mcp.py) starts a local MCP
server and checks that another plugin, the MCP tool, open chats’ old hook paths and every byte
of the existing settings survive an upgrade and a repeat install. It uses a temporary home
and makes no model calls.
Use disposable profiles for installation testing. Keep recordings, brand files, private profiles,
access tokens and build outputs outside release commits.

For portable GSD, run `python tests/test_gsd_portable.py`. To render the synthetic clip, check
the deck in a browser and exercise both workspace modes, use `python scripts/verify_plugins.py all --full`
with FFmpeg, ffprobe, Pillow and a Chromium-family browser. The [platform checks](../tests/platform-checks.md)
also cover installs against native host runtimes. The optional [Codex parity test](../tests/check_codex_layers.py)
uses a disposable home and the CLI's actual project configuration loader. After installing all
products in a test profile, [check discovery](../tests/check_codex_plugins.py) against the
app server. It verifies all packaged skills, their enabled state, installed path and content.

A-Lotta, WTF and State ship the same [local page module](../plugins/a-lotta/tools/localpage.py), because each plugin must
stand on its own. A-Lotta and WTF also share [page.py](../plugins/a-lotta/tools/page.py). Change one and copy it to the others. The [page tests](../tests/test_pages.py) compare them, check the local server and
drive the pages in a browser where one is installed.

## Package Video Pipeline

Keep [the portable manifest](../packaging/video-pipeline/plugin.json) in the packaging folder
until building the ZIP. A root plugin.json in the source folder takes precedence over the Codex
manifest. In Codex 0.177.3 that hid the Canva app while skills were still discovered.

Run tests first. From a clean checkout of the intended release commit, verify that the portable,
Claude Code and Codex manifest versions agree. The archive uses the committed plugin tree and
the portable manifest from the working tree.

```sh
mkdir -p dist
git archive --format=zip --output=dist/video-pipeline.zip \
  --add-file=packaging/video-pipeline/plugin.json HEAD:plugins/arch-linux/video-pipeline
```

The [release downloads](https://github.com/jedbjorn/ai-plugins/releases) can lag the marketplace.
Check the version on the selected release. GitHub's automatic source archives contain the repository,
whereas an attached plugin ZIP is a packaged artifact.

## Build the Pages site

Use an installed Chromium-family browser and Python 3.11 or newer. The site builder needs the
[pinned Markdown renderer](site/requirements.txt). These steps use uv to keep the dependency
separate from the plugin runtime.

```sh
uv run --no-project --with-requirements docs/site/requirements.txt python scripts/build_site.py
python3 scripts/check_site.py
python3 -m http.server 8000 --bind 127.0.0.1 --directory dist/site
```

Open the local preview at `http://127.0.0.1:8000/`. Check a narrow screen, both transcript
states, the presentation controls, GSD's review example, the A-Lotta, WTF and State examples in
light and dark, and each install prompt. A blocked clipboard should reveal and select the text. Stop
the local server when finished.

The [builder](../scripts/build_site.py) generates the review page from the
[fictional transcript and edit plan](examples/video) and builds a real
[example talk](examples/deck). It tests the unzipped copy with the web blocked and exports
a PDF. Fonts and their licenses come from the presentation plugin. The build directory
is disposable. Change the sources and rebuild.

GitHub Pages is configured for [GitHub Actions deployment](https://docs.github.com/en/pages/getting-started-with-github-pages/using-custom-workflows-with-github-pages).
The [workflow](../.github/workflows/pages.yml) tests pull requests in an Arch Linux container.
It renders and decodes a synthetic video on Arch Linux. Ubuntu and macOS build the examples with
Chrome, and Windows Server uses Edge. All three also check the native packages, GSD worktrees
and plain copies. The checks use synthetic data and leave personal host profiles alone.

A push to main or a manual run on main deploys the Linux site build after all four checks
pass. Check the [run history](https://github.com/jedbjorn/ai-plugins/actions/workflows/pages.yml)
and [live page](https://jedbjorn.github.io/ai-plugins/) after merging.

## What the counters count

- **Repository clones** use the total from [GitHub's traffic endpoint](https://docs.github.com/en/rest/metrics/traffic#get-repository-clones)
  for its 14-day window. The displayed date is when the reading was taken. Repeated and automated
  clones can count. GitHub restricts this endpoint to authorized readers.
- **Release ZIP downloads** sum the [asset download counts](https://docs.github.com/en/rest/releases/assets)
  of uploaded ZIPs across published releases, including prereleases. Checksum files, drafts,
  repository source archives and marketplace installs are excluded.

These are two different measures. Neither identifies users. Both the README badges and the site
show the sampling date. The [counter reader](../scripts/site_stats.py) tries to refresh them
at deployment. If one request fails it retains the dated value for that counter from
[the checked-in snapshot](site/counts.json).

The normal workflow token can read releases and usually lacks traffic access. To refresh the
baseline locally, use an authenticated GitHub CLI with traffic access and check the dates and
counts before committing the snapshot.

```sh
python3 scripts/site_stats.py
```

For clone refreshes on deployment, a maintainer can optionally configure a repository secret
named **TRAFFIC_TOKEN** with read-only **Administration** access for this repository. Keep the
token out of the checkout and client-side files. The workflow passes it only to the trusted
main-branch counter step. It never needs a visitor's credentials.
