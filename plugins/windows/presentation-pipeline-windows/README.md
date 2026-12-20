# Presentation Pipeline for Windows

**Windows 10 and 11 · Claude Code, ChatGPT desktop and Codex**

Build a branded HTML presentation you can open from a folder with the network disconnected.
Reveal a diagram one step at a time, show real product footage and follow your notes in a
second window.

[Try the four-slide example](https://jedbjorn.github.io/ai-plugins/examples/deck/) · [Get its PDF](https://jedbjorn.github.io/ai-plugins/examples/deck.pdf) · [Presentation guide](https://jedbjorn.github.io/ai-plugins/presentations.html)

## Copy and paste into your agent

```text
Install Presentation Pipeline from https://github.com/jedbjorn/ai-plugins in this app. Follow docs/agent-install.md and verify it.
```

Your agent builds a sample during installation. For your first talk, bring an old deck, logo,
website or style guide. Starting from scratch works too.

## Give it a brief

> I have three minutes with new volunteers. Explain our route in four slides. Reveal one stop
> at a time, give me speaker notes and leave the last slide up for questions. Show me the outline first.

| Skill | What happens |
| --- | --- |
| [Setup](skills/setup/SKILL.md) | Record your audience, equipment, privacy rules and delivery preferences. |
| [Brand](skills/brand/SKILL.md) | Read your materials or try three directions. Approve sample slides before production. |
| [Outline](skills/outline/SKILL.md) | Decide the story and which claims are real, illustrative or planned. |
| [Build](skills/build/SKILL.md) | Turn the approved outline into slides and check layout, controls and offline behavior in a browser. |
| [Footage](skills/footage/SKILL.md) | Prepare real clips and document any shortened waits. |
| [Export](skills/export/SKILL.md) | Test the unzipped copy, print one PDF page per slide or record a video. |

Your [presenter profile](templates/presentations.json) and [brand](templates/brand/brand.json) stay in your
workspace. Each talk gets its own [deck.json](templates/deck/deck.json). Ask the agent to revise that
source when you want changes. A rebuild replaces the contents of the output folder.

## Open and share

Open **dist/index.html**. With the default controls, Up and Down change slides, Left and Right
step through diagrams, and **N** opens the presenter window. Keep the whole folder together.
The ZIP includes speaker notes by default. Ask for a notes-free ZIP before sharing private cues.
The plugin prepares the files and leaves distribution to you.

### Windows

Use a local desktop session. Windows CLI support is partial.

The plugin looks for the installed Edge browser. It can also use Chrome or Brave. You need Python 3.10
or later, Pillow and FFmpeg. Poppler from MSYS2 helps read PDF brand guides. If Windows locks a
previous build, close the files it names and ask for another build.

The [macOS and Linux edition](../../arch-linux/presentation-pipeline) uses the same workspace files.
The Windows workflow has been tested on Windows 10 with Chromium and Windows 11 with Edge.

[Technical reference](REFERENCE.md) · [Slide layouts](skills/outline/layouts.md) · [All plugins](https://jedbjorn.github.io/ai-plugins/) · [Apache 2.0](LICENSE) · [Font licenses](templates/fonts)
