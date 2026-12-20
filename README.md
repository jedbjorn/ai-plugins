<h1 align="center"><a href="https://jedbjorn.github.io/ai-plugins/"><img src="docs/assets/banner.png" width="100%" alt="ai-plugins · Open-source plugins for Claude Code and Codex"></a></h1>

<p align="center">
  <strong><a href="#install-with-your-agent">Copy an install prompt</a></strong> ·
  <a href="https://jedbjorn.github.io/ai-plugins/#plugins">Try the demos</a> ·
  <a href="docs/README.md">Guides</a> ·
  <a href="https://github.com/jedbjorn/ai-plugins/releases">Releases</a> ·
  <a href="https://github.com/jedbjorn/ai-plugins/issues">Issues</a>
</p>

<p align="center">
  <a href="LICENSE"><img alt="Apache 2.0 license" src="https://img.shields.io/badge/license-Apache_2.0-445bf3"></a>
  <a href="https://github.com/jedbjorn/ai-plugins/actions/workflows/pages.yml"><img alt="Tests and Pages build" src="https://github.com/jedbjorn/ai-plugins/actions/workflows/pages.yml/badge.svg?branch=main"></a>
  <a href="docs/maintainers.md#what-the-counters-count"><img alt="Repository clones in the dated 14-day window" src="https://jedbjorn.github.io/ai-plugins/badges/clones.svg"></a>
  <a href="https://github.com/jedbjorn/ai-plugins/releases"><img alt="Downloads of published release ZIP files" src="https://jedbjorn.github.io/ai-plugins/badges/downloads.svg"></a>
</p>

**Edit video by transcript, build presentations that work offline, or get a second agent to check an edit.**
Give Claude Code or Codex the job in plain language. The plugins pair instructions with local tools so
you can inspect the cut, open the deck or compare the changes before deciding what to keep.

## Find your plugin

| Plugin | Claude Code | Codex CLI | Arch Linux | Other Linux | Windows 10/11 | macOS |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| [Video Pipeline](plugins/arch-linux/video-pipeline) | ✅ | ✅ | ✅ | ❌ | ❌ | ❌ |
| [Video Pipeline for Windows](plugins/windows/video-pipeline-windows) | ✅ | ❌ | ❌ | ❌ | ✅ | ❌ |
| [Presentation Pipeline](plugins/arch-linux/presentation-pipeline) | ✅ | ❌ | ✅ | ❌ | ❌ | ❌ |
| [Presentation Pipeline for Windows](plugins/windows/presentation-pipeline-windows) | ✅ | ❌ | ❌ | ❌ | ✅ | ❌ |
| [GSD](plugins/gsd) | ✅ | ✅ | ✅ | ✅ | ❌ | ❌ |

Look for a ✅ under **both** your agent and your operating system. ❌ means the package has no
supported setup there. GSD requires a local Linux CLI with hooks, delegation and local confirmation.
The two video editions target English speech and screen text.

## Install with your agent

Open a local chat in the folder where you want to work. Expand **one** option, copy the text and
paste it into your agent. It can handle installation if it has access to your machine. You decide
which permissions to grant. If it asks for a fresh session, reopen the same folder and ask it to finish setup.

<details>
<summary><b>Video Pipeline</b> · Arch Linux · Claude Code or Codex</summary>

```text
Install Video Pipeline from https://github.com/jedbjorn/ai-plugins on Arch Linux.
Use video-pipeline@ai-plugins in Claude Code or video-pipeline@video-tools in Codex.
Check the installed version and dependencies. Ask before adding system packages,
downloading the speech model or connecting Canva. Set up my channel in this folder
and show me a sample of the graphics before working on any footage.
Use docs/agent-install.md in that repository for the installation steps.
```

[First recording](docs/video.md) · [Plugin files](plugins/arch-linux/video-pipeline)

</details>

<details>
<summary><b>Video Pipeline</b> · Windows 10 or 11 · Claude Code</summary>

```text
Install video-pipeline-windows@ai-plugins for Claude Code on Windows 10 or 11
from https://github.com/jedbjorn/ai-plugins. Check the installed version, video
tools and MSYS2 fonts. Ask before installing dependencies or downloading the
speech model. Set up my channel in this folder with local thumbnails and show
me a sample of the graphics before working on any footage.
Use docs/agent-install.md in that repository for the installation steps.
```

[Windows setup](docs/video.md#windows) · [Plugin files](plugins/windows/video-pipeline-windows)

</details>

<details>
<summary><b>Presentation Pipeline</b> · Arch Linux · Claude Code</summary>

```text
Install presentation-pipeline@ai-plugins for Claude Code on Arch Linux
from https://github.com/jedbjorn/ai-plugins. Verify the installation and
check the browser and export tools. Ask before installing dependencies.
Set up a presentation workspace in this folder. Ask about my brand and
show me a sample deck I can open offline before building a real talk.
Use docs/agent-install.md in that repository for the installation steps.
```

[First presentation](docs/presentations.md) · [Plugin files](plugins/arch-linux/presentation-pipeline)

</details>

<details>
<summary><b>Presentation Pipeline</b> · Windows 10 or 11 · Claude Code</summary>

```text
Install presentation-pipeline-windows@ai-plugins for Claude Code on Windows 10 or 11
from https://github.com/jedbjorn/ai-plugins. Verify the installation and check
Edge and the export tools. Ask before installing dependencies. Set up a presentation
workspace in this folder. Ask about my brand and show me a sample deck I can
open offline before building a real talk.
Use docs/agent-install.md in that repository for the installation steps.
```

[Windows setup](docs/presentations.md#windows) · [Plugin files](plugins/windows/presentation-pipeline-windows)

</details>

<details>
<summary><b>GSD</b> · Local Linux · Claude Code or Codex</summary>

```text
Install GSD from https://github.com/jedbjorn/ai-plugins for this local Linux CLI.
Read plugins/gsd/README.md and review the hooks with me before enabling them.
Use gsd@ai-plugins for Claude Code or gsd@video-tools for Codex. For Codex,
show me the gsd-reader profile and required session settings first. Ask before
changing anything outside the plugin. Verify setup, leave project instructions
alone and walk me through a chat-only trial. I will confirm scope and approval.
Use docs/agent-install.md in that repository for the installation steps.
```

[Try the approval flow](docs/gsd.md) · [Plugin files](plugins/gsd)

</details>

[Installation help](docs/install.md) · [Claude Code marketplace](.claude-plugin/marketplace.json) · [Codex marketplace](.agents/plugins/marketplace.json)

## See what you get

### Video Pipeline

> Cut the false starts from my screen recording. Blur email addresses, keep the full demo and show me what you removed.

[![Video workflow from timed words and screen text through a review cut to files for upload](docs/assets/video-flow.svg)](docs/video.md)

Read the [example paper edit](https://jedbjorn.github.io/ai-plugins/examples/paper-edit.html#edit).
Expand a red row to see exactly which words came out of a fictional 25-second recording.
On your own footage the plugin also renders the cut, checks the words again and flags tight joins
for listening. Once you approve, it prepares thumbnails, chapters and an optional vertical Short.
You upload the release yourself.

**[Video guide](docs/video.md)** · [Arch Linux](plugins/arch-linux/video-pipeline) · [Windows](plugins/windows/video-pipeline-windows)

### Presentation Pipeline

> Turn this brief into a three-minute talk. Show the route one stop at a time and put the cues in my notes.

[![Presentation workflow from a brand sample and outline through browser checks to offline delivery](docs/assets/presentation-flow.svg)](docs/presentations.md)

Open [The city before six](https://jedbjorn.github.io/ai-plugins/examples/deck/) and press **N** for
the presenter window. Advance to slide two to see a diagram build. The same
[deck source](docs/examples/deck/deck.json) produces the
[offline ZIP](https://jedbjorn.github.io/ai-plugins/examples/deck.zip) and
[PDF](https://jedbjorn.github.io/ai-plugins/examples/deck.pdf). Video export is also available.

**[Presentation guide](docs/presentations.md)** · [Arch Linux](plugins/arch-linux/presentation-pipeline) · [Windows](plugins/windows/presentation-pipeline-windows)

### GSD

> Move the workshop to Friday at 10 in Room B, change Alex to Sam and give me a one-line summary. Preserve every other word.

[![GSD workflow with agreed scope, implementation, independent review, up to four corrections and explicit acceptance](docs/assets/gsd-flow.svg)](docs/gsd.md)

One agent works on a private copy. A fresh agent checks the result against the same agreement.
You can ask questions, request changes or accept the preview. Only a standalone **approve** in the
original chat plus local confirmation accepts the reviewed version.

**[GSD guide](docs/gsd.md)** · [Trial without files](plugins/gsd/README.md#first-use) · [Host test results](tests/gsd-host-checks.md)

## Your work stays yours

- **Keep your look.** Both media plugins can share `brand/brand.json` in your workspace.
  Their profiles, `channel.json` and `presentations.json`, keep your preferences between projects.
- **Review what leaves your machine.** Rendering, transcription and screen reading run locally.
  Your agent can still send context to its model provider. Online clips, brand sites and optional
  Canva designs need external services. Editable Canva thumbnails are available on Arch Linux.
- **Inspect the result.** Screen reading can miss a flash of text. Check the final video yourself.
  A presentation ZIP includes the speaker notes by default. Ask for a copy without notes before sharing.

[All guides](docs/README.md) · [Contributing and packaging](docs/maintainers.md) · [Apache 2.0](LICENSE) · [Bundled font licenses](plugins/arch-linux/presentation-pipeline/templates/fonts)
