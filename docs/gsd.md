# GSD

Use GSD when a small, unnoticed change would matter. Tell the main chat what to change and
what must stay the same. One agent proposes edits. A fresh agent checks the result against
the same agreement. You decide whether to accept the reviewed version.

[Explore an example review](https://jedbjorn.github.io/ai-plugins/#gsd) · [Get the install prompt](https://jedbjorn.github.io/ai-plugins/#install-gsd)

![Agree on scope, edit a private copy and review it independently. Up to four corrections can precede explicit acceptance.](assets/gsd-flow.svg)

## First task

Once you have [set up the local host](../plugins/gsd/README.md), try this in a fresh chat.
It gives both agents precise work without asking them to change a file.

```text
Use GSD for a chat-only edit. In “Alex meets the team on Monday at 9 in Room A.”
change Alex to Sam, Monday to Friday, 9 to 10 and Room A to Room B.
Preserve every other word. Return the revised sentence and a one-line summary.
```

1. **Check the offer.** The main chat summarizes what it can read, replace and create.
   For this example the deliverable stays in chat. Check the scope in the local confirmation.
2. **Read the preview.** Expect “Sam meets the team on Friday at 10 in Room B.” and
   a separate summary. An extra word, missing replacement or missing summary needs a correction.
3. **Try a follow-up.** Ask “Which four things changed?” The preview should remain available.
   Ask for Saturday instead and the old preview pauses while you agree on the new scope.
4. **Accept only the version you want.** Reply with the single word **approve** in lowercase
   in the original chat. Confirm locally. For a file task, check the exact destination before
   confirming. GSD verifies delivery and clears its private copies of the accepted task.

## What the agents see

The [coordinator](../plugins/gsd/skills/coordinator/SKILL.md) decides when to offer GSD.
Expect an offer for work with more than four meaningful steps, linked outputs or delicate
constraints. Routine edits can stay in normal chat. If you want a review, ask for GSD by name.

The [implementation agent](../plugins/gsd/skills/implementation/SKILL.md) receives the agreed
instructions and allowed inputs. A local helper applies proposed edits to a private copy.
The [reviewer](../plugins/gsd/skills/review/SKILL.md) gets the brief and the candidate so it
can check them independently. A failed review can trigger up to four corrections, each with a
fresh review. Outstanding findings go back to you.

Literal checks catch many missed replacements. Meaning, design and judgment still require a
careful read. GSD reports unavailable evidence. The [scripted trials](../tests/gsd-host-checks.md)
exercise host events and handoffs. They cannot establish how every model will handle your task.

## Working with files

Name the originals, destinations and constraints. Use ordinary files in existing directories
below your working folder. Include every existing destination among the inputs. GSD will refuse
links, protected metadata and other unsupported targets.

```text
Use GSD to make a copy of agenda.txt called friday.txt in this folder.
Change Monday to Friday in the copy. Keep the speaker order, times and
formatting. Check the new file against the original and let me preview it.
```

Git is recommended for private history. GSD works in an ordinary folder without initializing
your project. Separate snapshots are available if you opt out of Git. Word edits and
visual comparisons with PDFs need extra tools and supported document structures.
[Read the file limits](../plugins/gsd/REFERENCE.md#boundaries-and-recovery) before relying on them.

## Local setup

Both hosts require Linux, Python 3.11 or later, local lifecycle hooks, native delegation
and a trusted local confirmation prompt. Zenity is the simplest desktop option. Ask the agent
to check these before starting a real task.

- **Claude Code** has two bundled worker definitions. Keep ordinary host permission checks
  enabled. Inspect the [Claude hooks](../plugins/gsd/hooks/hooks.json) before enabling them.
- **Codex CLI** needs the [reader profile](../plugins/gsd/native/gsd-reader.toml) for ordinary
  workspace editing. Review the [session requirements](../plugins/gsd/README.md#codex) with
  the agent. Codex workers may inherit project instructions. A read-only session can run
  GSD without the profile but cannot make ordinary edits.
- **Communication standards** are optional. Inspect the [proposed text](../plugins/gsd/templates/communication.md)
  before choosing any instruction files. Skipping the offer leaves them untouched.

## If something stops

| What happened | What to do |
| --- | --- |
| A question came up before acceptance | Ask it in the original chat. Confirm the preview again when ready. |
| There is no local confirmation prompt | Leave the task pending. Ask the agent to check the desktop dialog or supported foreground terminal. |
| The original changed during review | Keep the newer original and reconcile the change before agreeing on a revision. |
| A save or cleanup was interrupted | Ask for status first. After a temporary failure, reply **retry** in the same chat to resume eligible work. |
| You no longer want the result | Cancel. Private work from the canceled task is retained separately. |

[Full recovery reference](../plugins/gsd/REFERENCE.md) · [Design notes](gsd-design.md) · [Host checks](../tests/gsd-host-checks.md)
