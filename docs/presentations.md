# Presentation Pipeline

Start with the audience and the decision you want them to make. Claude Code helps you
agree on an outline and a visual direction, then builds an HTML deck that travels with
its media, fonts and speaker notes.

[Open the example deck](https://jedbjorn.github.io/ai-plugins/examples/deck/) · [Install on Arch Linux](https://jedbjorn.github.io/ai-plugins/#install-presentation-pipeline) · [Install on Windows](https://jedbjorn.github.io/ai-plugins/#install-presentation-pipeline-windows)

![Approve a sample and an outline, build and test at three browser sizes, then deliver HTML, ZIP, PDF or video.](assets/presentation-flow.svg)

## Try a three-minute talk

[The city before six](https://jedbjorn.github.io/ai-plugins/examples/deck/) follows an imaginary
sound walk. The four slides use a title, a diagram that builds in stages, a list and a closing
invitation. Open the deck, then try these controls.

| Action | In this example |
| --- | --- |
| Jump to the route | Press Down once or [open slide two](https://jedbjorn.github.io/ai-plugins/examples/deck/#route). |
| Reveal one stop at a time | Use Left and Right or the labels under the diagram. |
| Open your notes | Press **N** or select **Presenter**. Allow this window if your browser blocks it. |
| Return to the title | Press Home. |

With reduced motion enabled, the completed diagram appears immediately. To test offline delivery,
[download the ZIP](https://jedbjorn.github.io/ai-plugins/examples/deck.zip), unzip it and open
**index.html**. Compare the second slide with the [PDF](https://jedbjorn.github.io/ai-plugins/examples/deck.pdf).
The printed page shows every stop at once.

## Brief your agent

After [installation](install.md), open a folder for presentations. Share a public brand site,
a style guide, Office files or a previous deck. If you have none, ask for three directions.
The agent draws a sample deck in the chosen style for you to review.

```text
Help me plan a three-minute talk for first-time volunteers on our sound walk.
I want them to try the route afterward. Use four slides and reveal the three
stops one at a time. Mark the times as illustrative. Give me the outline
and a brand sample to review before you build.
```

The presenter profile records who is talking, how you present and what should stay private.
The brand file assigns colors, type and motion. The two media pipelines can share a brand.
Ask to preserve existing video settings if your workspace already has them.

## From outline to slides

1. **Outline.** Agree on what the audience should remember. Mark each claim as real,
   illustrative or planned. Settle the story before investing in visuals.
2. **Build.** The agent writes the story as a [deck file](examples/deck/deck.json).
   The builder combines it with the [brand](examples/deck/brand.json), the
   [cover illustration](examples/deck/assets/dawn.svg) and [staged diagram](examples/deck/assets/route.svg).
   Adjust the source for revisions. Rebuilding replaces the output folder.
3. **Add footage.** Supply a real product recording or agree on what to capture. The agent
   trims clips, keeps a record of what is shown and identifies any waits it shortened.
4. **Check.** The browser opens each slide and diagram stage at desktop, laptop and phone sizes.
   The tools measure overflow and readability, exercise keys and the presenter window, and
   try loading the result with the web blocked. Inspect the contact sheets for design decisions.
   A layout check cannot decide whether your claim is convincing.

## Delivery

```text
Build the approved outline. Show me the review sheets and flag any placeholder
content. Make an offline ZIP without speaker notes for attendees and a
one-page-per-slide PDF. Test the extracted ZIP with the network blocked.
Keep my own copy with notes.
```

| Output | Best for | Before sharing |
| --- | --- | --- |
| HTML folder | Presenting | Keep the assets alongside the entry page. Use extended displays for notes. |
| ZIP | Handing off the interactive talk | Notes travel by default. Ask for a notes-free copy when needed. |
| PDF | Reading or printing | Check the still frames and completed diagrams. Motion and private cues are omitted. |
| Video | A timed walkthrough or a short teaser | Review the timing plan, final length and frames chosen for each slide. |

The plugin prepares local files. You choose how to distribute them.

## Arch Linux

[Presentation Pipeline](../plugins/arch-linux/presentation-pipeline/README.md) uses Claude Code,
Python, Pillow, FFmpeg and an installed Chromium-family browser. Poppler helps with PDF guides.
The agent can choose from [eleven layouts](../plugins/arch-linux/presentation-pipeline/skills/outline/layouts.md)
and combine generated flows, layers, timelines and hubs with custom SVG diagrams.

## Windows

[Presentation Pipeline for Windows](../plugins/windows/presentation-pipeline-windows/README.md)
runs in Claude Code on Windows 10 and 11. It can drive the Edge browser already installed.
If the build folder is locked, close the previous preview or export and ask the agent to retry.
Both editions read the same deck, presenter and brand files.

[Arch Linux reference](../plugins/arch-linux/presentation-pipeline/REFERENCE.md) · [Windows reference](../plugins/windows/presentation-pipeline-windows/REFERENCE.md) · [Privacy](install.md#privacy)
