# Installation reference for agents

When the user pastes an install request, finish it in this turn. Install only the requested
product in the current local app. Use the existing conversation to identify the host.
Do not start a brand interview, run a live model trial, ask the user to run commands or edit
their project. Leave other plugins, profiles, approval settings, integrations and instructions
alone. Never accept a permission prompt or license on the user's behalf.

## Install and verify

1. Use a fresh checkout of [jedbjorn/ai-plugins](https://github.com/jedbjorn/ai-plugins)
   in a temporary directory, or the user's verified up-to-date checkout. Inspect the installer
   and selected manifests there. The installer uses the host's own marketplace commands and
   registers the public source. Use the command below even if you're already in the repository.
   Leave off `--local`. That option is for explicit maintainer tests and would tie future
   updates to a temporary directory.
2. Select the product and host below. The installer and small samples run on Python 3.9+.
   Prefer Python 3.10+ for full media production. Check available interpreters, Homebrew
   and uv first. On Windows, use Python or the Python launcher instead of the Microsoft Store
   alias. If only uv is available, use `uv run --no-project --python 3.12 python` as the
   interpreter when permitted. Run this from the repository root with both placeholders replaced.

```sh
python3 scripts/install.py PRODUCT --host HOST
```

| Request | PRODUCT | macOS and Linux | Windows desktop |
| --- | --- | --- | --- |
| Video Pipeline | `video` | `video-pipeline` | `video-pipeline-windows` |
| Presentation Pipeline or slides | `slides` | `presentation-pipeline` | `presentation-pipeline-windows` |
| GSD | `gsd` | `gsd` | `gsd` |

| Current app | HOST | Marketplace |
| --- | --- | --- |
| Claude Code, including the desktop Code tab | `claude` | [ai-plugins](../.claude-plugin/marketplace.json) |
| ChatGPT desktop with local access | `chatgpt` | [video-tools](../.agents/plugins/marketplace.json) |
| Codex CLI | `codex` | [video-tools](../.agents/plugins/marketplace.json) |

3. Check the receipt for the enabled package, version and sample results. The video sample
   resolves four cuts into a 17-second paper edit. The slide sample builds offline HTML.
   GSD stages a correction on disposable files and tests a changed destination. Extra production
   tools can wait until needed. Do not initialize a workspace, connect Canva, download a speech
   model, grant hook trust or alter a Codex home to pass setup.
4. Clean up the temporary checkout you created after a successful GitHub installation. Report
   the installed version and what passed in one sentence. If the app loads skills in new chats,
   mention that once. End there. A normal installation never needs a separate setup request.

If the host itself requests permission, use its normal flow. If policy or a conflicting source
blocks installation, give the exact blocker. Never claim a plugin is enabled based only on
downloaded files. Windows CLI support is partial. For Windows desktop tools, run within the local
Windows runtime so the correct edition is selected.

## Host adapters

The [installer](../scripts/install.py) detects the local desktop runtime where available. If a
managed client provides its own installation tools, use those for the same package and verify
the installed folder with [the sample checker](../scripts/verify_plugins.py).

- **Claude Code.** Use the [plugin manager](https://code.claude.com/docs/en/plugins/install)
  with the GitHub source above and the selected name followed by `@ai-plugins`. Check the
  user-scope listing after installation. The Windows desktop app bundles its own runtime.
- **ChatGPT desktop and Codex.** Use the [OpenAI marketplace format](https://developers.openai.com/plugins/build/plugins)
  with the selected name followed by `@video-tools`. [Local plugins](https://learn.chatgpt.com/docs/plugins)
  need a session with computer access. If only the app's directory is available, open the relevant
  plugin there and identify any required user action. A cloud-only chat cannot inspect local tools.

Keep GitHub-backed installs independent of any temporary checkout. The installer's local-source
option is for maintainers using a persistent checkout or a disposable test profile.

## Optional protected GSD on Linux

Only when explicitly requested, use a separate local profile and the
[protected workflow](../plugins/gsd/REFERENCE.md#protected-linux-workflow). Finish any pending
task before changing editions. Create a persistent local source in a new directory with
[the builder](../scripts/prepare_guarded.py), register it with the host's local marketplace
manager and install `gsd@gsd-guarded`. Keep that directory. Never load both editions together.

Review the guarded hooks with the user before enabling them. Protected Codex workspace editing
needs the exact [reader](../plugins/gsd/native/gsd-reader.toml) in the active home's agents
directory, a restricted network, workspace-write sandbox and approvals set to never for that
session. Preserve conflicting files and unrelated settings. The protected mode needs native
delegation, Python 3.11+, a verified Linux host process and an interactive confirmation channel.
These requirements apply only to the optional protected workflow.
