# Video Pipeline for Windows

**Windows 10 and 11 · Claude Code, ChatGPT desktop and Codex · English speech and screen text**

Turn a long recording into a cut you can review line by line. Choose what stays in the
transcript, check the video and prepare the files for upload.

[Open an example paper edit](https://jedbjorn.github.io/ai-plugins/examples/paper-edit.html#edit) · [Video guide](https://jedbjorn.github.io/ai-plugins/video.html) · [Technical reference](REFERENCE.md)

## Copy and paste into your agent

```text
Install Video Pipeline from https://github.com/jedbjorn/ai-plugins in this app. Follow docs/agent-install.md and verify it.
```

Your agent verifies a sample edit during installation. Set up your channel with your first project.
Your preferences live in [channel.json](templates/channel.json) and [brand/brand.json](templates/brand/brand.json)
in your workspace. Expect a first-use download of about 1.6 GB for the default speech model.

## From recording to release

> Make a first cut of my demo. Keep the final take of each section, blur email addresses,
> and show me the cuts and the audio joins before you prepare a release.

1. Give the agent a short recording. It works from a copy, finds word timings and scans screen text
   on screen recordings. Tell it which names and details to hide.
2. Open **paper-edit.html** in the episode folder. Expand the cut lines, watch the rough cut
   and listen to close joins. Ask for changes by quoting the words around an edit.
3. Approve a cut. Pick a thumbnail and check the chapters, upload text and optional Short under
   **published/**. You decide when to upload.

| Skill | When to use it |
| --- | --- |
| [Setup](skills/setup/SKILL.md) | Set your fonts, colors, recording habits and privacy list. |
| [Draft](skills/draft/SKILL.md) | Make a cut by matching phrases and re-transcribing the result. |
| [Redact](skills/redact/SKILL.md) | Find and blur sensitive regions in a working copy. |
| [Audio](skills/audio/SKILL.md) | Compare microphone cleanup samples and measure loudness. |
| [Clips](skills/clips/SKILL.md) | Add requested online footage or page captures with credits. |
| [Headshot](skills/headshot/SKILL.md) | Pick a portrait from a numbered contact sheet. |
| [Thumbnails](skills/thumbnails/SKILL.md) | Compare local proofs or request editable Canva designs for one episode. |
| [Publish](skills/publish/SKILL.md) | Package an approved cut for manual upload. |

### Windows

Use a local desktop session. Windows CLI support is partial.

Full production uses Python 3.10 or later, Pillow, FFmpeg, ImageMagick, Tesseract, uv, and the MSYS2
UCRT64 builds of librsvg and fontconfig. Edge can capture pages for the optional clips workflow.
If a font falls back to the wrong face, ask the agent to check the MSYS2 tools and regenerate
the specimen before rendering anything else.

You can make thumbnails locally or opt into [editable Canva designs](skills/thumbnails/canva.md).
Review the artwork, copy and any embedded image metadata before sharing. Keep raw footage,
transcripts and the channel profile out of Canva. The [macOS and Linux edition](../../arch-linux/video-pipeline)
uses the same channel and brand files. Check paths and fonts when moving a workspace.

The Windows trials covered sample cuts, overlays, screen reading, blur, thumbnails and a Short.
Real-footage transcription and online montage downloads still need Windows field testing.

## Before sharing

The rendering, speech and screen tools run locally. The agent may send context to its model provider.
Review the final frames yourself, especially notifications that flash by. Check you can use any
outside clips. Rejected options and render intermediates can be removed after decisions, so tell
the agent which versions to keep.

[All plugins](https://jedbjorn.github.io/ai-plugins/) · [Report an issue](https://github.com/jedbjorn/ai-plugins/issues) · [Apache 2.0](LICENSE)
