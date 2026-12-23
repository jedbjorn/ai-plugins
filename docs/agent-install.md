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
   Leave off `--local`. That option registers the current folder and is reserved for
   explicit maintainer tests. If the catalog already points to a persistent checkout of this
   repository, verify its origin and revision and run the installer there. It reuses that
   registration. Never reset someone’s checkout or replace a conflicting catalog.
2. Select the product and host below. The installer and small samples run on Python 3.9+.
   Prefer Python 3.10+ for full media production. Check available interpreters, Homebrew
   and uv first. On Windows, use Python or the Python launcher instead of the Microsoft Store
   alias. If only uv is available, use `uv run --no-project --python 3.12 python` as the
   interpreter when permitted. Run exactly one command from the repository root. Choose the
   matching cell and substitute only the interpreter if needed. The installer selects the
   operating system and performs verification itself. Add no other flags or commands.

| Request | Claude Code or desktop Code tab | ChatGPT desktop | Codex CLI |
| --- | --- | --- | --- |
| Video Pipeline | `python3 scripts/install.py video --host claude` | `python3 scripts/install.py video --host chatgpt` | `python3 scripts/install.py video --host codex` |
| Presentation Pipeline or slides | `python3 scripts/install.py slides --host claude` | `python3 scripts/install.py slides --host chatgpt` | `python3 scripts/install.py slides --host codex` |
| GSD | `python3 scripts/install.py gsd --host claude` | `python3 scripts/install.py gsd --host chatgpt` | `python3 scripts/install.py gsd --host codex` |
| A-Lotta | `python3 scripts/install.py a-lotta --host claude` | `python3 scripts/install.py a-lotta --host chatgpt` | `python3 scripts/install.py a-lotta --host codex` |
| WTF | `python3 scripts/install.py wtf --host claude` | `python3 scripts/install.py wtf --host chatgpt` | `python3 scripts/install.py wtf --host codex` |
| State | `python3 scripts/install.py state --host claude` | `python3 scripts/install.py state --host chatgpt` | `python3 scripts/install.py state --host codex` |

3. Check the receipt for the enabled package, version and sample results. The video sample
   resolves four cuts into a 17-second paper edit. The slide sample builds offline HTML.
   GSD stages a correction on disposable files and tests a changed destination. A-Lotta, WTF and State
   serve an example page on this computer without opening a browser. Extra production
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

Use the [Claude catalog](../.claude-plugin/marketplace.json) for Claude Code and the
[OpenAI catalog](../.agents/plugins/marketplace.json) for ChatGPT desktop and Codex.
The media package IDs are `video-pipeline` and `presentation-pipeline`, each with a
`-windows` suffix on Windows. The package IDs `gsd`, `a-lotta`, `wtf` and `state`
are the same on all platforms.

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

## Existing GSD installs

For an upgrade, use the same one-step installer. Never switch profiles, change shell launch
options, configure a reader, disable an MCP server, copy account data or change approval or
network settings for GSD. Do not edit the user’s shell startup files. Use the installer for
Codex upgrades so it can preserve existing 0.1 hook paths used by open conversations.
Leave those files in place. A fresh chat picks up the new version.

A user returning from the 0.1 workflow may have a second profile or a chat started with extra
restrictions. Preserve unfinished work and old sessions. If asked to recover missing tools,
check the normal app’s installed plugins and use the affected integration’s own read-only
connection check. Report the profile difference. Leave other connections untouched.
