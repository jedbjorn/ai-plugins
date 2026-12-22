# GSD

Ask for a change and see a result another agent has checked. The main conversation keeps
the agreement, handles your corrections and waits for your decision.

[Follow a review](https://jedbjorn.github.io/ai-plugins/#gsd) · [Copy the install request](https://jedbjorn.github.io/ai-plugins/#install-gsd)

![The agreed task passes to an implementation agent, a fresh reviewer and then the user.](assets/gsd-flow.svg)

## First task

Paste this into a local agent that can start fresh workers. No files are needed.

> Use GSD. In “Alex meets the team on Monday at 9 in Room A.” change Alex to Sam,
> Monday to Friday, 9 to 10 and Room A to Room B. Preserve every other word.
> Give me the revised sentence and one line summarizing the changes.

The coordinator confirms the scope once. One agent drafts the answer. A fresh reviewer
compares the source and result with the same four requirements. If the draft still
says Room A, the reviewer sends it back. Each correction gets a new review. After
four corrections, any unresolved issues return to you.

A passing preview should read **Sam meets the team on Friday at 10 in Room B.**
The summary should account for all four replacements. Ask “What changed?” to inspect
the reasoning, request a revision, or reply **approve** in the original chat. Any clear yes works.

## Try it on code

> Use GSD to fix the date filter on the orders page. Reproduce the bug with a test first.

In a Git repository, the worker gets a worktree of your whole project on a new branch. It uses its
normal tools to explore, edit and run tests, and commits there. A fresh reviewer reads the diff and
runs the checks again. Independent pieces can go to several workers at once, each in its own
worktree. Your checkout stays as it is until you accept the branch. Uncommitted changes are not
in a new worktree, so the coordinator asks if the task needs them.

The [routing guide](../plugins/gsd/skills/coordinator/references/routing.md) suggests a worker, model
and check for each kind of task, with fallbacks. These are suggestions. Your main agent decides, and
you can name the models you want.

## Try it on other files

> Use GSD to update the meeting date in agenda.txt and invitation.txt. Change March 7
> to March 14. Keep the times, names, spacing and every other word unchanged.
> Show me both versions before replacing either file.

Outside a repository, GSD makes copies of the named files. Each agent gets a separate folder.
You don't need Git. Each worker gets the agreed brief and only
the requested source material. The reviewer compares the proposed files with clean input
copies, independently of the first agent’s explanation.

Before saving, GSD checks for changes to the originals or reviewed files. If you edited
a file in the meantime, the coordinator stops to reconcile the versions. A verified save
clears the task copies. Publishing, sending and pushing require separate instructions.

## What setup changes

Your agent installs the plugin and verifies it on a sample. The standard workflow leaves
your settings, other tools, Git history and project instructions alone. Python 3.9 or newer
supports file tasks. Use a local chat with native delegation. On Windows, prefer the desktop
app. [Check your host](install.md#tested-setups).

A [short reminder](../plugins/gsd/hooks/hooks.json) helps the agent offer a check for
delicate work or more than four steps. If your host keeps hooks off, say **Use GSD**.
Ask separately if you want to adopt the [optional communication standards](../plugins/gsd/templates/communication.md).

## Limits and recovery

The scope, routing and approval rules are guidance for the agents. Workers keep their normal tools. Worktrees keep edits apart. They
are not a permissions boundary. Host instructions, integrations and local permissions
still apply. Keep backups. A multi-file save can stop partway through. If it does,
preserve the temporary copies and compare them with each destination before retrying.

| Situation | What to expect |
| --- | --- |
| No separate worker is available | The main agent does the work and tells you it had no independent review. |
| A suggested model is unavailable | The agent uses the next one or the main chat's model. |
| A check needs a missing viewer or font | The reviewer marks the check unverified. |
| You change the request | The old preview is set aside and a new scope is agreed. |
| The host requests access | You decide whether to grant the specific host permission. |

## Already using an older version?

In 0.1, workers could only read files and could not run code. Update to give them their normal tools
and a worktree of your repository.

Older versions could lead you to launch a separate profile with fewer tools. Keep any
unfinished work in that session. Open your usual app and paste the same
[install request](https://jedbjorn.github.io/ai-plugins/#install-gsd) to update GSD.
Your other plugins, connected apps, MCP servers and approval settings stay in place.

[How GSD handles files](../plugins/gsd/REFERENCE.md) · [Test evidence](../tests/platform-checks.md) · [All guides](README.md)
