# ai-plugins

Open-source plugins for [Claude Code](https://code.claude.com), published as a plugin marketplace.

## Install

In a Claude Code session:

```
/plugin marketplace add jedbjorn/ai-plugins
/plugin install video-pipeline@ai-plugins
/plugin install presentation-pipeline@ai-plugins
```

From a shell, the same works as `claude plugin marketplace add jedbjorn/ai-plugins` and
`claude plugin install <plugin>@ai-plugins`.

## Plugins

| Plugin | What it does |
| :- | :- |
| [video-pipeline](plugins/video-pipeline) | From raw footage to a published video in your own brand: transcript-based draft edit, blurring of personal details on screen, headshot pick, thumbnails, upload text and a vertical Short. |
| [presentation-pipeline](plugins/presentation-pipeline) | Offline HTML presentations in your own brand: diagrams that build in stages, real product footage, a synchronized notes window, and exports to a zip, a PDF and a video. Reads your brand from a site, a PDF, Office files or nothing at all, and proves every slide in a browser. |

video-pipeline is English only for now: recordings spoken in English with an English screen. Both are tested
on Linux only. The skills locate their tools through Claude Code's `${CLAUDE_SKILL_DIR}`.

## Licence

Apache 2.0, see [LICENSE](LICENSE).
