# GSD

Tell the main chat what you want to change and what must stay the same. For a request with more than
four meaningful steps, linked outputs or delicate constraints, GSD offers to write down the agreement,
delegate the work and have a fresh agent check it. A routine typo stays in normal chat.

**Git is strongly recommended and optional.** GSD uses it privately, including when you start in an
ordinary folder. Your project needs no repository, branch setup or commits. Ask to turn off Git during
setup to use separate snapshots instead.

## Install locally

This first build targets **Linux** with the native Codex CLI or Claude Code CLI, Python 3.11+,
local lifecycle hooks and native delegation. **Both tested hosts need local sender confirmation
when you agree to a task and when you accept its result.** A Linux desktop with Zenity is the
simplest setup. Install only from a checkout you trust. The commands
below use the repository root as the current directory. Each host keeps its own installation.

### Claude Code

```sh
claude plugin marketplace add "$PWD"
claude plugin install gsd@ai-plugins
```

Open a fresh Claude Code session. Ask **Set up GSD** or use `/gsd:coordinator` for setup.
The bundled agents use Read and preload one assigned skill apiece. Leave normal permission checks
enabled. Claude may prompt when the coordinator calls the helper or a worker reads a private preview.

### Codex

For ordinary editing, install the bundled `gsd-reader` native agent profile once. Review
[its settings](native/gsd-reader.toml) first. The commands below place one file in your
personal agents directory, skip an existing file of that name and leave `config.toml` alone.

```sh
codex plugin marketplace add "$PWD"
codex plugin add gsd@video-tools
mkdir -p "${CODEX_HOME:-$HOME/.codex}/agents"
cp --no-clobber plugins/gsd/native/gsd-reader.toml "${CODEX_HOME:-$HOME/.codex}/agents/"
codex --sandbox workspace-write --ask-for-approval never
```

The Codex marketplace in this repository is named `video-tools`. Review and trust this plugin's
hooks in `/hooks`, then ask **Set up GSD**. Keep the final launch settings for GSD sessions.
[Codex children share the parent sandbox](https://learn.chatgpt.com/docs/agent-configuration/subagents?surface=cli).
The main chat can make routine edits. The native profile removes worker shell and patch tools,
apps, memories and the automatic skill catalog. The hook verifies the installed profile and
worker identity before handing out the task. Unverified MCP servers, writable plugin data,
changed roles and unavailable delegation stop protected work. A read-only session can run
GSD without the profile, but ordinary file edits are unavailable there.

**Codex also loads existing AGENTS.md instructions into child threads**, including an optional
communication addendum. GSD flags that context during setup and alongside the scope question
in affected folders. The native profile cannot suppress project instructions just for workers.
GSD keeps the original instructions and settings intact. Claude's agent definitions use
`omitClaudeMd`. Host policy and applicable path rules still apply.

## First use

Setup checks hook access, native role definitions, session permissions, private storage, Git and
local confirmation. The coordinator checks the available delegation tools. A successful native
handoff is the final test of delegation. Trusting hooks is separate from changing project files.

GSD asks whether to show optional communication standards for this folder. You can skip them.
On interest it shows the [complete text](templates/communication.md), paths, conflicts and proposed
changes. Choose only the named operations you want, for example `append AGENTS.md` or
`create CLAUDE.md`. A local prompt verifies the choice. Existing instructions, permissions and
line endings are preserved. Repeating setup leaves a matching block alone. GSD never silently
changes global instructions or host settings. Revisit setup to change preferences.

After setup, ask for work in your usual words. Try this in a scratch folder.

> In this paragraph, change Monday to Friday, 9 to 10, Room A to Room B and Alex to Sam.
> Return the updated paragraph and a one-line summary here. Preserve every other word.
> “Alex meets the team on Monday at 9 in Room A.”

1. Check the Read, Replace and Create summary. Answer naturally if the scope is right.
   The local confirmation shows your original reply and the exact offer. Confirm only
   if both are correct. You can ask questions or decline first.
2. Check the reviewed preview. GSD handles up to four corrections in the background. It reports
   blockers or outstanding findings instead of declaring partial work finished.
   Ask questions freely. If you request a change, GSD pauses the previous result and
   confirms the updated scope before a fresh review.
3. Reply **`approve`** by itself in the original chat. The local prompt confirms that you sent it.
   After saving and verifying the exact reviewed version, GSD removes its private task copies.
   For a chat answer the reviewed text stays in chat. Publishing or sending is a separate decision.

For the example above, expect **Sam meets the team on Friday at 10 in Room B.** and a separate
one-line summary. Ask “What changed, exactly?” before approval. The same preview should remain
available. To test a revision, ask to switch Friday to Saturday. Expect an updated scope and
a freshly reviewed preview before acceptance.

The prompt events on these clients do not establish human authorship on their own. GSD uses a
local Zenity confirmation on a Linux desktop, with a fallback on a supported foreground line
terminal. If neither is available, the offer or preview stays pending. A raw-mode terminal or background
hook may have no usable terminal. There is no model-facing approval switch. Review the exact paths
before confirming.

## Boundaries and recovery

- The main chat judges complexity. The [routing table](skills/coordinator/references/routing.md)
  and a short [prompt hook](https://learn.chatgpt.com/docs/hooks?surface=cli) guide it without a
  separate model request. The rule cannot guarantee any particular model's judgment. If automatic
  reminders are unavailable, explicitly ask for GSD to discuss scope. Protected delegation and
  acceptance require working hooks.
- GSD supports chat text and named ordinary files in existing directories under the current folder.
  Include each existing destination among the inputs. Hidden Git metadata, symlinks, hardlinks,
  privileged files and boot-file writes through a task are refused. Preserve backups independently.
- Workers receive the agreed Markdown, authorized files and checks as data. They can return complete
  files or unique literal replacements. New copies start from the agreed source. Repairs use
  the last reviewed candidate. A helper stages the edits. It never runs worker-supplied code.
  The helper checks declared literal replacements against the original, including exact chat edits.
  It checks each observation in all applicable outputs, compares linked Word and PDF page renders
  and verifies a requested one-line summary separately. Meaning and other appearance checks rely
  on the independent reviewer. Every listed output must be new or changed.
  Code that needs execution, a missing viewer or other unavailable evidence must be reported as
  unverified. For Word replacements within a single text run and isolated PDF export or visual checks,
  install Bubblewrap, LibreOffice and Poppler with the needed fonts. These tools are optional for
  ordinary text tasks. Complex Word fields, macros and split runs may need a different tool.
- Git snapshots use a separate private repository. Copy mode uses no Git. The helper also checks a
  byte and permission inventory. A mismatch or changed destination pauses the affected operation.
  Reply `retry` after a temporary failure during the initial snapshot. If Git was interrupted between
  recorded stages, GSD may be unable to verify the new metadata. It keeps those files and stops.
  In that case, cancel the pending task and agree a fresh one. Cancellation keeps the old copies.
  After an interrupted save or cleanup, reply `retry` to finish the accepted delivery. If a destination changed, reconcile
  the newer version before agreeing a revision. The helper verifies original permissions, group,
  access-control entries and extended attributes before exchange. If it cannot preserve them,
  the original stays in place. Unexpected temporary data is retained and reported.
- Cancellation keeps private work separately and returns the conversation to normal. An unrelated
  task's approval cannot remove the canceled work. Missing confirmation or an exhausted review
  budget leaves pending copies intact. The [Claude hook interface](https://code.claude.com/docs/en/hooks)
  can also see background events. Never treat a notification as a user's acceptance. Task cleanup
  leaves the optional communication text, installation preferences and replay-prevention identifiers
  in place. Chat history, model-provider retention and backups are controlled by the host.
- The trust boundary is the locally reviewed plugin, its installed host and the operating system.
  Other people or programs with unrestricted access to the same account can change that environment.
  Use only trusted integrations. This build requires Linux local file handles, atomic exchanges and
  host process verification. Native Windows, macOS and remote or managed clients are unverified.

## Validation

From the repository root, run `python3 -m unittest discover -s tests`. The offline fixtures use
temporary projects and fake host events. See `tests/gsd-host-checks.md` in the repository
for CLI versions, native handoffs, the limits of scripted testing and the remaining hands-on check.

[Apache 2.0](LICENSE)
