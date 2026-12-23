# State

**Claude Code, ChatGPT desktop and Codex · macOS, Linux and Windows**

Where are we at with this ridiculous thing I asked you to do in one chat with all those subagents? State shows it on one page.

[Guide](https://jedbjorn.github.io/ai-plugins/state.html)

## Copy and paste into your agent

```text
Install State from https://github.com/jedbjorn/ai-plugins in this app. Follow docs/agent-install.md and verify it.
```

Needs Python 3.9 or later and a current browser. Its automated checks pass on macOS, Linux and Windows.

## First use

> State? Track this project and show me where we are.

After that you don't have to ask. When your main agent pushes, a [small hook](hooks/hooks.json) shows it the open items and it
checks off what is finished. The [tool](tools/state.py) works out the progress, the time left and the timeline.

[Source](https://github.com/jedbjorn/ai-plugins/tree/main/plugins/state) · [Report an issue](https://github.com/jedbjorn/ai-plugins/issues) · [Apache 2.0](LICENSE)
