---
name: thumbnails
description: Design YouTube thumbnails for an episode, reuse presenter photos, create original compositions and editable Canva designs in the channel style. Use for thumbnail-only work without packaging the whole release.
---

# Thumbnail workflow

Read [runtime notes](../../runtime.md). Set `P` to the absolute path of `../../tools`
from the resolved directory containing this SKILL.md. Run `python3 "$P/channel.py" show --json`
from the project. Set `B` to `brand_file` and use the settings in `channel`.
Honor the user's requested scope. Do not start a release or an experiment.

Load the channel's `publish.thumbnails.guide` relative to the workspace root when set.
Read [art direction](direction.md) for concepts. Use the channel examples as references,
with freedom to create a fresh composition. Verify claims from the actual episode.

1. Get the working title, the strongest real moments and the requested number of options.
   Choose a suitable portrait from the configured index or the episode pick. Use
   [headshot](../headshot/SKILL.md) only if needed. If faces are disabled use a face-free
   composition. Work from privacy-reviewed evidence.
2. When `publish.thumbnails.mode` is `canva` or the user requests it, follow
   [Canva production](canva.md) through creation and verification. Include the edit link
   in the same review as the proofs. Do not wait for a separate Canva request.
3. For local-only work use the channel layouts below or [classic rendering](../publish/thumbnails.md).
   Review at full size, 320 and 168 px. Preserve reusable assets during cleanup.

## Local rendering

The layout file lives at `thumbnail-templates/layouts.json` beside the brand JSON.
Each layout has a background, title and ordered layers. A box defines x, y, width and height.
Files are relative to the layout file. Text names use the brand's font roles.
List the available fields before making a new spec.

```sh
python3 "$P/thumbnail_set.py" "$B" work/thumb --list
python3 "$P/thumbnail_set.py" "$B" work/thumb-a --layout discussion --fields edit/thumb-a.json
```

For each idea write a JSON object with every displayed slot. For example, a discussion
layout might use `{"line1":"Is it","line2":"worth it?","line3":"A week with the tool","portrait":"../thumbnails/headshot.jpg"}`.
Use the actual listed keys. Paths are relative to the spec. Empty text hides that line.
Supply every image and text field for an episode so no demo claim or photo leaks through.
Use a fresh output directory for each render. Without fields the tool builds examples.
Use `--zip-only` if local proof dependencies are unavailable. Copy only the reviewed JPG
to the episode thumbnails folder and, for an approved release, the published folder.
