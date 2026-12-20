# GSD

**Local Linux · Claude Code and Codex CLI**

Agree on a change once. One agent prepares it and a fresh agent checks the result against
the same brief. You see the preview before the result is saved. Routine one-off edits can
stay in ordinary chat.

[Try the example](https://jedbjorn.github.io/ai-plugins/#gsd) · [Guide](https://jedbjorn.github.io/ai-plugins/gsd.html) · [Verification and recovery](REFERENCE.md)

## Copy and paste into your agent

```text
Install GSD from https://github.com/jedbjorn/ai-plugins for this local Linux CLI.
Read plugins/gsd/README.md and review the hooks with me before enabling them.
Use gsd@ai-plugins for Claude Code or gsd@video-tools for Codex. For Codex,
show me the gsd-reader profile and required session settings first. Ask before
changing anything outside the plugin. Verify setup, leave project instructions
alone and walk me through a chat-only trial. I will confirm scope and approval.
Use docs/agent-install.md in that repository for the installation steps.
```

Use a trusted installation with Python 3.11 or later, native delegation and working
lifecycle hooks. Both tested hosts require local confirmation when you agree to a task
and when you accept the result. A Linux desktop with Zenity is the simplest option.
A supported foreground terminal can also work. Without a usable prompt, delivery waits.

Git is strongly recommended. GSD can use its own private repository even in an ordinary folder.
It leaves your project’s history alone. Ask for separate snapshots during setup to work without Git.

### Claude Code

Keep normal permission checks enabled. Review the [hooks](hooks/hooks.json) and start a fresh
session. Ask **Set up GSD**. The [two agent definitions](agents) give each worker read access
and its assigned skill. Claude Code may ask before the coordinator calls the helper or a worker
opens a private preview.

### Codex

Review the [hooks](hooks/codex.json) and the [gsd-reader profile](native/gsd-reader.toml)
with your agent. For ordinary editing it needs to install that exact file in your personal
agents folder. Preserve any existing file with the same name and resolve conflicts first.
The profile restricts the workers. It leaves your main chat able to edit within the workspace.

The tested setup uses a restricted network and a workspace-write session with the approval
policy set to never. This prevents escalation requests. Have the agent explain the session
settings before you opt in. A read-only session can work without the profile but cannot do
ordinary file edits. Trust only the hooks you have reviewed, then start a fresh session and
ask **Set up GSD**.

Codex may also load project instructions into workers, including the optional communication
standards. GSD flags that context. Unverified integrations or writable plugin storage can
prevent handoff. [The host reference](REFERENCE.md) covers the trust boundary and recovery.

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

## What GSD can check

- A [coordinator](skills/coordinator/SKILL.md) records the inputs, permitted outputs and checks.
  The [implementation agent](skills/implementation/SKILL.md) proposes edits on private copies.
  A [fresh reviewer](skills/review/SKILL.md) compares them with the agreed brief.
- GSD supports chat text and named ordinary files inside your folder. Existing destinations
  must be among the inputs. Code execution and checks missing a viewer can remain unverified.
  Word edits and linked PDF checks have [additional requirements](REFERENCE.md).
- Ask a question to keep the preview. Ask for a change to reopen scope. Cancel to leave the
  original alone and retain private work separately. Sending or publishing is a separate choice.

[Host test results](https://github.com/jedbjorn/ai-plugins/blob/main/tests/gsd-host-checks.md) · [All plugins](https://jedbjorn.github.io/ai-plugins/) · [Apache 2.0](LICENSE)
