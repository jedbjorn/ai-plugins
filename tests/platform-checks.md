# Native plugin checks

**20 December 2026** · Local tests used synthetic media, throwaway profiles and disposable
project folders. Each installation was checked against its actual host package path.

| Machine | Host runtime | Packages verified |
| --- | --- | --- |
| Arch Linux x86-64 | Claude Code 2.1.353 and Codex CLI 0.179.0 | Video Pipeline, Presentation Pipeline and GSD |
| macOS 26.6.2 arm64 | Claude desktop’s bundled Claude Code 2.1.325, standalone Claude Code 2.1.332, ChatGPT desktop 26.1111.21308 with bundled Codex 0.169.0-alpha.11.1, and standalone Codex CLI 0.172.0 | All three, including HTML, PDF, ZIP and video export |
| Windows 10 Pro build 19045 | Claude desktop’s bundled Claude Code 2.1.330 and an isolated copy of Codex CLI 0.179.0 | Both native Windows media packages and GSD, including HTML, PDF, ZIP and video export |

The desktop tests above use the apps’ bundled plugin managers. They verify marketplace
installation, enablement and the installed files. We also queried the OpenAI app servers for
the active skills. Each discovered 8 video, 6 presentation and 3 GSD skills with the expected
package IDs, paths and source text. The Windows CLI check does not exercise ChatGPT's Windows UI.
Windows CLI support is partial. A browser-only conversation does not have local tools.

## What ran

- **Video.** Resolve the example transcript from 25 seconds to four keeps totaling 17 seconds.
  Build the review page. Generate picture and sound with FFmpeg, render the actual cut, check
  the streams with ffprobe and decode the result. Expected H.264 at 1920 × 1080 with AAC.
  Generate a two-page editable thumbnail ZIP with non-ASCII text and check its contents.
  This local packaging test does not send anything to Canva.
- **Slides.** Build the four-slide example with the bundled fonts. Run the browser checks at
  1920 × 1080, 1366 × 768 and 390 × 844. Check layout, offline playback, navigation and presenter
  controls. Open the unzipped copy with network access blocked and verify the PDF export.
- **GSD.** Exercise separate Git worktrees and plain copies, corrections, a stale preview,
  replacement of an interrupted worker, exact byte evidence, binary outputs, modified destinations,
  links, approval-time saving and cleanup. Both macOS and Windows
  initially exposed a false positive when a read changed the last-access timestamp. The fix
  checks identity, size, mode, modification time and content without treating reads as edits.

## Live GSD checks

Sonnet 5.5 ran the chat-only task in Claude Code on Linux and in the signed-in macOS desktop
session. Both runs loaded the installed plugin and used separate implementation and review
agents. On Linux, GPT-6.2-Sol ran the installed coordinator skill in a read-only Codex session
with two fresh workers. All three returned the four requested edits and a one-line summary,
then stopped at the preview. The macOS ChatGPT account did not offer Sol during this test.

On Windows, Sonnet in Claude desktop reached the approval step using the role instructions
from the separate test installation. The app used general workers because the named roles
were outside its active profile. It flagged an unverified tool-use constraint.

In a second Linux trial, Sonnet and Sol each used the installed file workflow to change
Tuesday to Friday in a synthetic meeting memo. The first Sonnet reviewer correctly stopped
when its reader hid the final newline. With the new comparison file, a fresh read-only
reviewer verified the one-byte length difference and preserved LF. Sol verified CRLF.
Both left the originals untouched before approval. The automated tests also exercise saving.

These checks do not certify every model, optional integration, language, real recording or
desktop policy. The macOS video check also recognized the synthetic screen text and loaded
the speech library. It did not download the default speech weights.

## Repeat locally

Use an isolated host profile for these checks. In a checkout, run
`python scripts/verify_plugins.py all --full` with FFmpeg, ffprobe, Pillow, Git and a
Chromium-family browser available. The [installer](../scripts/install.py) accepts
`--local --full` to register the checkout and exercise one installed package.
Run [the app server check](check_codex_plugins.py) with the disposable profile containing all
three packages. The [protected Linux host checks](gsd-host-checks.md) cover the optional hook-based workflow.
