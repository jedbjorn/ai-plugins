# Install with your agent

Pick a plugin, copy its request and paste it into a local Claude Code or Codex chat.
Your agent can handle the installation and check the result. You keep control of permissions,
optional downloads and connected services.

[Choose a plugin and copy the prompt](../README.md#install-with-your-agent)

## Pick the right edition

Use the [compatibility chart](../README.md#find-your-plugin) to match both the host and the operating
system. The agent needs access to its local plugin manager and the folder where you want to work.

| What you have | What to use |
| --- | --- |
| Claude Code on Arch Linux | [Video](../plugins/arch-linux/video-pipeline/README.md), [presentations](../plugins/arch-linux/presentation-pipeline/README.md) or [GSD](gsd.md) |
| Claude Code on Windows 10 or 11 | [Video for Windows](../plugins/windows/video-pipeline-windows/README.md) or [presentations for Windows](../plugins/windows/presentation-pipeline-windows/README.md) |
| Codex CLI on Arch Linux | [Video](../plugins/arch-linux/video-pipeline/README.md) or [GSD](gsd.md) |
| Either local CLI on other Linux distributions | [GSD](gsd.md) with its local prerequisites |

The [Claude Code catalog](../.claude-plugin/marketplace.json) is named **ai-plugins**.
The [Codex catalog](../.agents/plugins/marketplace.json) is named **video-tools**, including
for GSD. Seeing different names for the same repository is expected.

## What happens after you paste

1. **The agent checks the fit.** It identifies your local host, the operating system,
   the official source and any existing installation. Choose just one edition per workflow.
2. **The host installs the plugin.** Review any trust prompts yourself. Ask the agent to
   confirm the exact plugin name, version and whether it is enabled. It should tell you
   about missing permissions or a required restart.
3. **Open a fresh chat if needed.** Return to the same working folder. Keep your channel,
   presentations and private files outside the plugin installation. Ask the agent to
   finish setup using the request below.

```text
Finish setting up the plugin I just installed in this folder. Check the tools
it needs and show me a small example. Tell me what you verified and what
still needs my permission. Leave existing project files intact.
```

## How to tell it worked

- **Video Pipeline** shows sample graphics and finds your channel profile in a new chat.
  Ask for a short [before-and-after audio sample](video.md#audio) before trying a full edit.
- **Presentation Pipeline** opens a sample deck. Try a diagram and the presenter window.
  Review [the delivery options](presentations.md#delivery) before sharing.
- **GSD** verifies hooks, local confirmation and native delegation. Complete a
  [chat-only trial](gsd.md#first-task) to see an independent review without editing a file.

## Privacy

The plugins run local tools for media processing, speech recognition, screen reading, file checks
and browser tests. Your agent still uses its host and model provider. Prompts, transcripts, file
contents or screenshots the agent reads may become model context. Review your host's data settings
before using sensitive material.

The first video transcription downloads a model. Reading websites, fetching outside clips and
creating editable Canva designs use the network. Decide what to share. A deck can run completely
offline after it is built. Take private notes out of shareable copies.

The Arch Linux video plugin includes a connection to Canva. You can leave it disconnected and
make thumbnails locally. If you connect it, approve the public text and specific artwork, including
embedded metadata, before the agent sends them. Keep recordings, transcripts and channel profiles
out of Canva. Check [what the thumbnail skill shares](../plugins/arch-linux/video-pipeline/skills/thumbnails/canva.md)
and [Canva's privacy policy](https://www.canva.com/policies/privacy-policy/) before using it.

## Troubleshooting

| Symptom | Ask your agent to… |
| --- | --- |
| The plugin appears installed but the skill is missing | Check the enabled state and exact catalog name, then tell you if a fresh session is needed. |
| A plugin cannot be found | Confirm the repository is jedbjorn/ai-plugins, refresh its catalog, and check the host and platform against the table. |
| Setup cannot see my brand or footage | Check the active working folder and resolve the profile and asset paths there. |
| The host refuses an action | Explain the missing permission or organization policy. Keep the unfinished step visible. |
| I want to update or uninstall | Identify the installed package and data it owns first. Preserve workspaces and private projects. Confirm the result in a new session. |

Still stuck? [Report an issue](https://github.com/jedbjorn/ai-plugins/issues) with your OS,
host version, plugin name and a redacted error. Leave out personal footage and private profiles.

[Claude Code plugin help](https://code.claude.com/docs/en/plugins/install) · [Codex plugin help](https://learn.chatgpt.com/docs/plugins) · [All guides](README.md)
