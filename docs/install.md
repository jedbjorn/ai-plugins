# Install with your agent

[Copy one request](https://jedbjorn.github.io/ai-plugins/#install) and paste it into a local
chat in Claude Code, ChatGPT desktop or Codex. Your agent chooses the right package, installs
it and checks a small example. You can also use **View prompt** on the website to open a
[prepared draft in ChatGPT desktop](https://learn.chatgpt.com/docs/app/commands).
Read it and send it when ready.

A host may ask you to allow access or load the new skills in your next chat. Installation
leaves your working folder alone. Your first creative project is the time to choose a brand,
audience or channel style.

## Tested setups

| Platform | What we exercised |
| --- | --- |
| macOS on Apple silicon | All three plugins through Claude Code, the ChatGPT desktop app’s bundled plugin manager and Codex CLI. |
| Windows 10 desktop | All three plugins through the ChatGPT and Claude desktop runtimes. Both produced a video, an offline deck and a reviewed file change. |
| Linux | Claude Code and Codex, with plugin tests on Arch Linux and examples on Ubuntu. |
| Windows CLI | Partial support. We verified all three packages with the Codex plugin manager. Terminal setup and discovery can vary by shell. Prefer a desktop app. |

Use the [Claude Code desktop Code tab](https://code.claude.com/docs/en/desktop) or a local
[ChatGPT desktop or Codex session](https://learn.chatgpt.com/docs/plugins) that can work with files.
A web-only conversation cannot use a plugin installed solely on your computer. GSD also needs
independent agents. See the [native checks](../tests/platform-checks.md) for precise coverage.

The table covers Video Pipeline, Presentation Pipeline and GSD. A-Lotta, WTF and State are new.
Their automated checks pass on macOS, Linux and Windows, and their pages opened in the default browser on macOS and Linux.
Installing them through a host app has been tested on Linux.

## What your agent checks

- **[Video Pipeline](video.md)** resolves a transcript into a 17-second paper edit. Rendering
  uses FFmpeg. OCR, graphics, speech and online clips have additional tools.
- **[Presentation Pipeline](presentations.md)** builds the four-slide example. Browser
  checks and PDF export use Chrome, Edge, Chromium or Brave.
- **[GSD](gsd.md)** works through a correction on sample copies and checks that newer edits
  are preserved. Ordinary use needs no special host profile or permission settings.
- **[A-Lotta](a-lotta.md)**, **[WTF](wtf.md)** and **[State](state.md)** serve an example page on this computer. They need Python 3.9 or
  later and a current browser.

Both media plugins use the same edition on macOS and Linux. The source folder retains its
original name, `arch-linux`, for compatibility with existing installs. On Windows the agent
selects the native edition. The [Claude marketplace](../.claude-plugin/marketplace.json) is
called **ai-plugins**. [ChatGPT and Codex](../.agents/plugins/marketplace.json) use **video-tools**
for all plugins.

## Privacy

The plugins run local tools for media processing, speech recognition, screen reading, file checks
and browser tests. Your agent still uses its host and model provider. Prompts, transcripts, file
contents or screenshots the agent reads may become model context. Review your host's data settings
before using sensitive material.

The first video transcription downloads a model. Reading websites, fetching outside clips and
creating editable Canva designs use the network. Decide what to share. A deck can run completely
offline after it is built. Take private notes out of shareable copies.

A-Lotta and WTF keep a page's content and your answers in your user profile until the agent closes the
page. The page is reachable only from this computer, through a private link. Your agent reads what you send.
State keeps its list the same way until the agent deletes it.

Both video editions include an optional connection to Canva. You can leave it disconnected and
make thumbnails locally. If you connect it, approve the public text and specific artwork, including
embedded metadata, before the agent sends them. Keep recordings, transcripts and channel profiles
out of Canva. Check [what the thumbnail skill shares](../plugins/arch-linux/video-pipeline/skills/thumbnails/canva.md)
and [Canva's privacy policy](https://www.canva.com/policies/privacy-policy/) before using it.

## Troubleshooting

| Symptom | Ask your agent to… |
| --- | --- |
| The plugin appears installed but the skill is missing | Check the enabled state and exact catalog name, then tell you if a fresh session is needed. |
| An older GSD session is missing connected tools | Check the normal profile and the affected app’s connection. [Upgrading GSD](gsd.md#already-using-an-older-version) leaves saved connections in place. |
| A plugin cannot be found | Confirm the repository is jedbjorn/ai-plugins, refresh its catalog, and check the host and platform against the table. |
| Setup cannot see my brand or footage | Check the active working folder and resolve the profile and asset paths there. |
| The host refuses an action | Explain the missing permission or organization policy. Keep the unfinished step visible. |
| I want to update or uninstall | Identify the installed package and data it owns first. Preserve workspaces and private projects. Confirm the result in a new session. |

Still stuck? [Report an issue](https://github.com/jedbjorn/ai-plugins/issues) with your OS,
host version, plugin name and a redacted error. Leave out personal footage and private profiles.

[Claude Code plugin help](https://code.claude.com/docs/en/plugins/install) · [ChatGPT and Codex plugin help](https://learn.chatgpt.com/docs/plugins) · [All guides](README.md)
