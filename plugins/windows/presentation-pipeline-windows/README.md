# Presentation Pipeline for Windows

**Windows 10 and 11 · Claude Code**

Build a branded HTML presentation you can open from a folder with the network disconnected.
Reveal a diagram one step at a time, show real product footage and follow your notes in a
second window.

[Try the four-slide example](https://jedbjorn.github.io/ai-plugins/examples/deck/) · [Get its PDF](https://jedbjorn.github.io/ai-plugins/examples/deck.pdf) · [Presentation guide](https://jedbjorn.github.io/ai-plugins/presentations.html)

## Copy and paste into your agent

```text
Install presentation-pipeline-windows@ai-plugins for Claude Code on Windows 10 or 11
from https://github.com/jedbjorn/ai-plugins. Verify the installation and check
Edge and the export tools. Ask before installing dependencies. Set up a presentation
workspace in this folder. Ask about my brand and show me a sample deck I can
open offline before building a real talk.
Use docs/agent-install.md in that repository for the installation steps.
```

If the host needs a fresh session, reopen the same folder and ask it to finish Presentation Pipeline
setup. Bring an old deck, a logo, a website or a style guide. Starting from scratch works too.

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

Setup looks for the installed Edge browser. It can also use Chrome or Brave. You need Python 3.10
or later, Pillow and FFmpeg. Poppler from MSYS2 helps read PDF brand guides. If Windows locks a
previous build, close the files it names and ask for another build.

The [Arch Linux edition](../../arch-linux/presentation-pipeline) uses the same workspace files.
The Windows workflow has been tested end to end on Windows 11 with Edge.

[Technical reference](REFERENCE.md) · [Slide layouts](skills/outline/layouts.md) · [All plugins](https://jedbjorn.github.io/ai-plugins/) · [Apache 2.0](LICENSE) · [Font licenses](templates/fonts)
