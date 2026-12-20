# Video Pipeline

Start with the sentence that should stay. The agent turns your choices into timed cuts,
renders a draft and checks the words it can hear against the edit you requested.

[See a real paper edit](https://jedbjorn.github.io/ai-plugins/examples/paper-edit.html#edit) · [Install on Arch Linux](https://jedbjorn.github.io/ai-plugins/#install-video-pipeline) · [Install on Windows](https://jedbjorn.github.io/ai-plugins/#install-video-pipeline-windows)

![The plugin matches words to timestamps, makes a draft for review and prepares files for manual upload.](assets/video-flow.svg)

## A first cut

The [sample transcript](examples/video/transcript.json) follows a short walk at dawn.
Two asides interrupt the walk. The [edit plan](examples/video/paper-edit.json) keeps four
phrases. The plugin resolves their boundaries and builds a review page. These are fictional
words and times so you can inspect the edit without sharing footage.

| In the source | Decision | What you hear |
| --- | --- | --- |
| 0–4 s | Keep | What does the city sound like before six? |
| 4–8 s | Cut | First, the… sorry, let me start again. |
| 8–12 s | Keep | First, the baker rolls up the metal shutters. |
| 12–16 s | Cut | Can you move a little to the left? |
| 16–25 s | Keep | A bus rounds the corner, then birds by the river. |

The result runs **17 seconds**. Open the [review page](https://jedbjorn.github.io/ai-plugins/examples/paper-edit.html)
and expand either red row. The time in brackets belongs to the source. The time beside
it tells you where to look in the draft. The question at the top explains one decision
the editor has left to you.

## Try your own recording

Choose a short English recording with English screen text. Open your channel folder in your
local agent. After [setup](install.md), give it the recording name and the changes you want.

```text
Make a review cut of my demo. Keep the question at the start and the last
complete take of each answer. Remove instructions to the camera operator.
Blur email addresses on screen. Show me the review page and a listening
sample of the tightest joins. Stop there so I can check the draft.
```

Setup creates a sample sheet of graphics, a [channel profile](../plugins/arch-linux/video-pipeline/templates/channel.json)
and a [brand file](../plugins/arch-linux/video-pipeline/templates/brand/brand.json).
The profile remembers names, transcription spellings, the facecam position and the details
you want hidden. The brand file controls colors, fonts, cards and thumbnail layout. If you also
make [presentations](presentations.md), ask the agent to keep the shared brand and add the
settings needed for slides.

## What happens to the footage

1. **Transcribe.** Local speech recognition gives each word a timestamp. The default model
   downloads once, about 1.6 GB. Allow room for working copies and renders too.
2. **Check the screen.** On screen recordings the agent looks for patterns in your privacy
   list and other personal details. It blurs a working copy, checks the covered areas again and
   uses that copy for edits. Brief pop-ups and small text can escape a scan. Watch for both.
3. **Choose takes.** The agent writes a list of phrases to keep. It uses pauses around the
   words to set cut points, renders the draft and transcribes the result to catch missing words.
   Listen for clipped consonants and abrupt transitions even if the transcripts match.
4. **Review.** Open the latest rough cut and the paper edit together. Quote the words
   around a change, for example “Put the breath back before ‘then a bus’.” Check blurs
   again after a revision. The source recording stays separate.

## Audio

```text
Give me two short samples of the same quiet passage, one unchanged and one
with steady fan noise reduced. Measure loudness and peaks. Leave the source
untouched and let me choose before applying cleanup to the full recording.
```

The audio skill can scan a folder and reuse measurements from unchanged files.
Drafts and Shorts aim for −14 integrated LUFS and −1.5 dBTP before encoding by default.
Those are the plugin's targets. Ask for the encoded file's measured levels too.
Noise and breath reduction are optional.

## From approval to release

| Look in | What to expect |
| --- | --- |
| `source/` | The original recordings |
| `content/<episode>/` | The rough cut and the paper edit to review |
| `content/<episode>/edit/` | The edit plan, blur boxes, overlays and rebuild details |
| `published/<episode>/` | The approved MP4, thumbnail options and upload copy with chapters |
| `published/<episode>-short/` | An optional captioned vertical Short, cover and upload copy |

The headshot skill can make a numbered contact sheet. Pick a frame to use across thumbnails.
Ask for online clips or a montage only if you want them. Review the sources, credits and your
right to publish the material. **You upload by hand.** Tell the agent which alternate
versions you want to keep before accepting a release and clearing render files.

## Arch Linux

[Video Pipeline for Claude Code and Codex](../plugins/arch-linux/video-pipeline/README.md)
has eight skills. The separate thumbnails skill lets you make a set of proofs without packaging
a release. Reuse an approved portrait or select a frame. Editable Canva designs are optional.
Review the selected artwork and public text, including image metadata, before sending them.
Keep the raw footage and private profiles out of the design.

## Windows

[Video Pipeline for Windows](../plugins/windows/video-pipeline-windows/README.md) runs in
Claude Code on Windows 10 and 11. Its seven skills include local thumbnails during release
packaging. Setup checks the native video tools and MSYS2 UCRT64 for font discovery and SVG
rendering. If a graphic uses a fallback font, ask the agent to check the font search path
and regenerate the specimen. This edition has less field testing for transcription of real
footage and for online montages.

[Arch Linux reference](../plugins/arch-linux/video-pipeline/REFERENCE.md) · [Windows reference](../plugins/windows/video-pipeline-windows/REFERENCE.md) · [Privacy](install.md#privacy)
