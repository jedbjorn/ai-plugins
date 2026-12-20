# Native plugin checks

**20 December 2026** · Local tests used synthetic media, throwaway profiles and disposable
project folders. Each installation was checked against its actual host package path.

| Machine | Host runtime | Packages verified |
| --- | --- | --- |
| CachyOS (Arch Linux), x86-64 | Claude Code 2.1.353 and Codex CLI 0.179.0 | Video Pipeline, Presentation Pipeline and GSD |
| macOS 26.6.2 arm64 | Claude desktop’s bundled Claude Code 2.1.325, standalone Claude Code 2.1.332, ChatGPT desktop 26.1111.21308 with bundled Codex 0.169.0-alpha.11.1, and standalone Codex CLI 0.172.0 | All three, including HTML, PDF, ZIP and video export |
| Windows 10 Pro build 19045 | Claude desktop’s bundled Claude Code 2.1.330, ChatGPT desktop 26.1215.5372.0 with Codex 0.179.0-alpha.5.1 and standalone Codex CLI 0.179.0 | Both native Windows media packages and GSD, including HTML, PDF, ZIP and video export |

The desktop tests above use the apps’ bundled plugin managers. They verify marketplace
installation, enablement and the installed files. We also queried the OpenAI app servers for
the active skills. Each discovered 8 video, 6 presentation and 3 GSD skills with the expected
package IDs, paths and source text. On Windows, the Store package's copy was visible but Windows
denied execution. The installer found the signed per-user runtime that the running app uses.
Windows CLI support is partial. A browser-only conversation cannot access a local installation.

## Paste-to-install checks

On Linux, Sonnet 5.5 and GPT-6.2-Sol each received the three published install requests,
one per conversation. Each started in a verified GitHub checkout. A test interpreter redirected
marketplace operations to a separate profile. Both agents used the real plugin managers and
returned a successful sample result for each product in the same turn. These trials exercised
the install decisions and receipts. They did not test a host's first sign-in or permission UI.

On one slide install, Sonnet initially tried to register the temporary checkout. The test
profile rejected that command and Sonnet retried with the public source. A second trial
also tried an invented option before succeeding. The reference now spells out the exact
installer invocation for each product and host.

On Windows, all three [desktop links](https://jedbjorn.github.io/ai-plugins/#install) opened
in the signed-in ChatGPT app. The text in each draft matched the published request exactly.
Each waited for the user to send it. We tested the actual installs separately in disposable
profiles so the desktop account kept its existing plugins.

## Existing plugins and MCP servers

The [compatibility test](test_gsd_mcp.py) starts a local MCP server in a disposable profile,
installs a second plugin and simulates a previous GSD registration. It queries the real Codex
app server for the design tool and the other plugin. It repeats both checks after upgrading
to GSD 0.2.1 and after a second install, comparing the entire settings file byte for byte.
The test calls a sample 0.1 hook at the same absolute path an open conversation would use.
It verifies that the old files survive unchanged while a new session discovers only the new
GSD skills. A separate failure test checks that recovery leaves replacement files alone.
The test passed with the Windows and macOS ChatGPT runtimes and Linux Codex CLI.
It uses no account or model. The Arch Linux job runs it with the distribution's Codex package.
On Linux we also installed the actual [0.1.0](https://github.com/jedbjorn/ai-plugins/tree/6c67d2e/plugins/gsd)
and [0.1.1](https://github.com/jedbjorn/ai-plugins/tree/c5efc1e/plugins/gsd) packages in
separate profiles. After an upgrade and repeat install, the manager selected 0.2.1 in
each profile and the checksums of the previous files and settings still matched.

The plugin now ships only the portable workspace helper and a static reminder. The historical
host adapter, reader profile and intercepting hooks live in a test fixture outside the package.

## What ran

- **Video.** Resolve the example transcript from 25 seconds to four keeps totaling 17 seconds.
  Build the review page. Generate picture and sound with FFmpeg, render the actual cut, check
  the streams with ffprobe and decode the result. Expected H.264 at 1920 × 1080 with AAC.
  Generate a two-page editable thumbnail ZIP with non-ASCII text and check its contents.
  This local packaging test does not send anything to Canva.
- **Speech.** Transcribe a 27-word synthetic English recording on each system. Check the
  words, non-overlapping timestamps and bounds against the audio. All three matched after
  normalizing “7” to “seven.” Linux used cached large-v3-turbo weights. Windows and macOS
  used tiny.en in temporary test directories.
- **Screen redaction.** Find “BLUEBIRD” in six of six samples, generate a mask, render the
  recording and read it again. All three systems found zero matches afterward and still
  read “Public meeting notes” in every sample. On Windows and Linux this reproduced a
  failure with only English language data installed. Tesseract returned plain text with a
  successful exit code. Video Pipeline 0.8.2 requests word positions directly and rejects
  malformed results. [The regression test](test_video_ocr.py) also checks that a previous
  clean scan cannot clear a different recording of the same length.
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

Windows ChatGPT's signed-in runtime also ran GPT-6.2-Sol. The first noninteractive attempt
stopped at a permission prompt when trying to read the skill. With the installed skill texts
provided directly, two fresh agents completed the chat task, verified all four replacements
and stopped at the preview. We repeated the trial in the ChatGPT desktop interface. The
Subagents panel showed a completed implementation and an independent passing review.
This exercised the chat workflow while Windows command setup remained incomplete.

In a second Linux trial, Sonnet and Sol each used the installed file workflow to change
Tuesday to Friday in a synthetic meeting memo. The first Sonnet reviewer correctly stopped
when its reader hid the final newline. With the new comparison file, a fresh read-only
reviewer verified the one-byte length difference and preserved LF. Sol verified CRLF.
Both left the originals untouched before approval. The automated tests also exercise saving.

These checks do not certify every model, optional integration, language, real recording or
desktop policy. Review the final recording visually before sharing it.

## Repeat locally

Use an isolated host profile for these checks. In a checkout, run
`python scripts/verify_plugins.py all --full` with FFmpeg, ffprobe, Pillow, Git and a
Chromium-family browser available. The [installer](../scripts/install.py) accepts
`--local --full` to register the checkout and exercise one installed package.
Run [the app server check](check_codex_plugins.py) with the disposable profile containing all
three packages. The [historical Linux checks](gsd-host-checks.md) cover the retired 0.1 hooks.
