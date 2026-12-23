<h1 align="center"><a href="https://jedbjorn.github.io/ai-plugins/"><img src="docs/assets/banner.png" width="100%" alt="ai-plugins · Open-source plugins for Claude Code, ChatGPT and Codex"></a></h1>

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

**Edit video by transcript, build presentations that work offline, or get a second agent to check an edit.
Answer questions in batches, settle conflicting decisions and see where a long job stands.**
Give your agent the job in plain language. Inspect the cut, open the deck or compare changes
before deciding what to keep.

## Find your plugin

| Plugin | Claude Code | ChatGPT / Codex | macOS | Linux | Windows desktop | Windows CLI |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| [Video Pipeline](plugins/arch-linux/video-pipeline) | ✅ | ✅ | ✅ | ✅ | ✅ | 🟡 Partial |
| [Presentation Pipeline](plugins/arch-linux/presentation-pipeline) | ✅ | ✅ | ✅ | ✅ | ✅ | 🟡 Partial |
| [GSD](plugins/gsd) | ✅ | ✅ | ✅ | ✅ | ✅ | 🟡 Partial |
| [A-Lotta](plugins/a-lotta) | ✅ | ✅ | ✅ | ✅ | ✅ | 🟡 Partial |
| [WTF](plugins/wtf) | ✅ | ✅ | ✅ | ✅ | ✅ | 🟡 Partial |
| [State](plugins/state) | ✅ | ✅ | ✅ | ✅ | ✅ | 🟡 Partial |

Use a local session with access to your files. On Windows, start in the desktop app.
Command-line support on Windows is partial. [See the tested setups](docs/install.md#tested-setups).

## Install with your agent

**Copy one request. Paste it into your agent.** It picks the right edition for this computer,
installs it and runs a sample. Your app may show a permission prompt or load the plugin in a new chat.

### Install Video Pipeline

```text
Install Video Pipeline from https://github.com/jedbjorn/ai-plugins in this app. Follow docs/agent-install.md and verify it.
```

### Install Presentation Pipeline

```text
Install Presentation Pipeline from https://github.com/jedbjorn/ai-plugins in this app. Follow docs/agent-install.md and verify it.
```

### Install GSD

```text
Install GSD from https://github.com/jedbjorn/ai-plugins in this app. Follow docs/agent-install.md and verify it.
```

### Install A-Lotta

```text
Install A-Lotta from https://github.com/jedbjorn/ai-plugins in this app. Follow docs/agent-install.md and verify it.
```

### Install WTF

```text
Install WTF from https://github.com/jedbjorn/ai-plugins in this app. Follow docs/agent-install.md and verify it.
```

### Install State

```text
Install State from https://github.com/jedbjorn/ai-plugins in this app. Follow docs/agent-install.md and verify it.
```

[Installation help](docs/install.md) · [Claude Code marketplace](.claude-plugin/marketplace.json) · [ChatGPT and Codex marketplace](.agents/plugins/marketplace.json)

## See what you get

### Video Pipeline

> Cut the false starts from my screen recording. Blur email addresses, keep the full demo and show me what you removed.

[![Video workflow from timed words and screen text through a review cut to files for upload](docs/assets/video-flow.svg)](docs/video.md)

Read the [example paper edit](https://jedbjorn.github.io/ai-plugins/examples/paper-edit.html#edit).
Expand a red row to see exactly which words came out of a fictional 25-second recording.
On your own footage the plugin also renders the cut, checks the words again and flags tight joins
for listening. Once you approve, it prepares thumbnails, chapters and an optional vertical Short.
You upload the release yourself.

**[Video guide](docs/video.md)** · [macOS and Linux](plugins/arch-linux/video-pipeline) · [Windows](plugins/windows/video-pipeline-windows)

### Presentation Pipeline

> Turn this brief into a three-minute talk. Show the route one stop at a time and put the cues in my notes.

[![Presentation workflow from a brand sample and outline through browser checks to offline delivery](docs/assets/presentation-flow.svg)](docs/presentations.md)

Open [The city before six](https://jedbjorn.github.io/ai-plugins/examples/deck/) and press **N** for
the presenter window. Advance to slide two to see a diagram build. The same
[deck source](docs/examples/deck/deck.json) produces the
[offline ZIP](https://jedbjorn.github.io/ai-plugins/examples/deck.zip) and
[PDF](https://jedbjorn.github.io/ai-plugins/examples/deck.pdf). Video export is also available.

**[Presentation guide](docs/presentations.md)** · [macOS and Linux](plugins/arch-linux/presentation-pipeline) · [Windows](plugins/windows/presentation-pipeline-windows)

### GSD

> Move the workshop to Friday at 10 in Room B, change Alex to Sam and give me a one-line summary. Preserve every other word.

[![GSD workflow with agreed scope, implementation, independent review, up to four corrections and explicit acceptance](docs/assets/gsd-flow.svg)](docs/gsd.md)

One agent works in its own Git worktree, or on a copy of your files. A fresh agent checks the result
against the same agreement. You can ask questions, request changes or reply **approve** in the
original chat to accept it. Workers can edit, run and test code with their normal tools.

**[GSD guide](docs/gsd.md)** · [Trial without files](plugins/gsd/README.md#first-use) · [Host test results](tests/platform-checks.md)

### A-Lotta

> Ask me everything you still need to know about this project.

When a lot of questions pile up, your agent opens them in your browser, ten at a time. Answer some now and the
rest whenever you like. The chat keeps going, and your agent picks up each answer as you send it.

**[A-Lotta guide](docs/a-lotta.md)** · [Plugin](plugins/a-lotta)

### WTF

> What the f\*\*k did I say? Consolidate my decisions and show me the conflicts.

Your agent gathers decisions from the chat, instruction files, memory and notes, and merges the repeats.
Conflicts come first. You choose what holds, and it cleans up the local files.

**[WTF guide](docs/wtf.md)** · [Plugin](plugins/wtf)

### State

> State? Where are we at with this ridiculous thing I asked you to do?

One page shows what needs you, what is in progress, not started, planned for later and done. When your agent pushes, it
checks off what is finished. The progress, the time left and the timeline are worked out from the pace so far.

**[State guide](docs/state.md)** · [Plugin](plugins/state)

## Your work stays yours

- **Keep your look.** Both media plugins can share `brand/brand.json` in your workspace.
  Their profiles, `channel.json` and `presentations.json`, keep your preferences between projects.
- **Review what leaves your machine.** Rendering, transcription and screen reading run locally.
  Your agent can still send context to its model provider. Online clips, brand sites and optional
  Canva designs need external services. Check the public artwork and image metadata before sharing.
- **Inspect the result.** Screen reading can miss a flash of text. Check the final video yourself.
  A presentation ZIP includes the speaker notes by default. Ask for a copy without notes before sharing.

[All guides](docs/README.md) · [Contributing and packaging](docs/maintainers.md) · [Apache 2.0](LICENSE) · [Bundled font licenses](plugins/arch-linux/presentation-pipeline/templates/fonts)
