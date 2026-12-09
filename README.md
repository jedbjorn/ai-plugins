# ai-plugins

Open-source plugins for [Claude Code](https://code.claude.com), published as a plugin marketplace.

## Install

In a Claude Code session:

```
/plugin marketplace add jedbjorn/ai-plugins
/plugin install video-pipeline@ai-plugins
```

From a shell, the same works as `claude plugin marketplace add jedbjorn/ai-plugins` and
`claude plugin install video-pipeline@ai-plugins`.

## Plugins

| Plugin | What it does |
| :- | :- |
| [video-pipeline](plugins/video-pipeline) | From raw footage to a published video in your own brand: transcript-based draft edit, blurring of personal details on screen, headshot pick, thumbnails, upload text and a vertical Short. |

English only for now: recordings spoken in English with an English screen. Tested on Linux only. The skills
locate their tools through Claude Code's `${CLAUDE_SKILL_DIR}`.

## Licence

Apache 2.0, see [LICENSE](LICENSE).
