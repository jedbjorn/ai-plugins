# GSD

Ask for a change and see a result another agent has checked. The main conversation keeps
the agreement, handles corrections and asks before merging or saving files.

[Follow a review](https://jedbjorn.github.io/ai-plugins/#gsd) · [Copy the install request](https://jedbjorn.github.io/ai-plugins/#install-gsd)

![The agreed task passes to an implementation agent, a fresh reviewer and then the user.](assets/gsd-flow.svg)

## First task

Paste this into a local agent that can start fresh workers. No files are needed.

> Use GSD. In “Alex meets the team on Monday at 9 in Room A.” change Alex to Sam,
> Monday to Friday, 9 to 10 and Room A to Room B. Preserve every other word.
> Give me the revised sentence and one line summarizing the changes.

If the request is clear, the coordinator can start right away. It uses the chat's question tool
for decisions that would change the result. If five or more questions remain and A-Lotta is
available, it can collect the answers together.

One agent drafts the answer. A fresh reviewer compares the source and result with the brief.
If the draft still says Room A, the reviewer points to the missed venue. The worker changes A to B.
The reviewer checks that correction and the surrounding text. This job needs no test suite.
Speculation and preferences don't trigger repairs. The coordinator settles disagreements against
the brief. If a real defect persists, it can try a different fix within the four-correction limit.
It finishes unaffected work, reports any remaining gap and asks for help only when a decision,
fact or permission must come from you.

The answer should read **Sam meets the team on Friday at 10 in Room B.** with a summary
of all four replacements. Chat answers finish there. For research, the reviewer can check key
claims against sources. Neither task needs a Git branch or an approval to return the answer.

## Try it on code

> Use GSD to fix the date filter on the orders page. Reproduce the bug with a test first.

The coordinator writes one short brief for the worker and reviewer. It names the expected
behavior, what must stay unchanged, which tests matter and whether the result needs a live check.
For the date filter, the worker might add a failing test for an order placed late on the last day,
fix the filter and rerun that case.

The reviewer reads the diff and checks the evidence. A missed boundary case gets a small patch
and a focused re-review. At the final checkpoint, GSD runs any required broader tests once and
reviews the result against the whole brief. If the task requires checking the orders page live,
GSD checks up front for a browser and sample orders. It tells you if it couldn't verify the page.

A single review can cover the entire task. Before adding another check, GSD identifies which
requirement is at risk and what evidence would change the decision. For example, a mobile layout
fix might need a comparison at phone and desktop widths. If the action handlers are unchanged,
existing button tests can still cover them.

For Git edits, workers normally use separate worktrees. Uncommitted changes stay in your checkout.
The coordinator accounts for those if the task depends on them. You approve the version before
GSD merges it.

The [routing guide](../plugins/gsd/skills/coordinator/references/routing.md) helps the coordinator
choose a capable agent from what is available. You can set a preference or require a specific model.

## Try it on other files

> Use GSD to update the meeting date in agenda.txt and invitation.txt. Change March 7
> to March 14. Keep the times, names, spacing and every other word unchanged.
> Show me both versions before replacing either file.

Outside a repository, GSD makes copies of the named files. Each agent gets a separate folder.
You don't need Git. Each worker gets the agreed brief and only
the requested source material. The reviewer compares the proposed files with clean input
copies, independently of the first agent’s explanation.

Reply **approve** or give a clear yes in the original chat to accept the preview.
Before saving, GSD checks for changes to the originals or reviewed files. If you edited
a file in the meantime, the coordinator stops to reconcile the versions. A verified save
clears the task copies. Publishing, sending and pushing require separate instructions.

## What setup changes

Your agent installs the plugin and verifies it on a sample. The standard workflow leaves
your settings, other tools, Git history and project instructions alone. Python 3.9 or newer
supports file tasks and drift reports. Use a local chat with native delegation. On Windows, prefer the desktop
app. [Check your host](install.md#tested-setups).

A [short reminder](../plugins/gsd/hooks/hooks.json) helps the agent offer a check for
delicate work or more than four steps. If your host keeps hooks off, say **Use GSD**.
Ask separately if you want to adopt the [optional communication standards](../plugins/gsd/templates/communication.md).

## Drift reports

When the work strays from the brief, GSD includes one HTML report at delivery. It covers what
happened, how the team responded and any remaining impact. For example, it can record an unintended
desktop layout change during a mobile fix or repeated test runs outside the plan. A correction
stays in the report even after it passes review. If nothing drifted, GSD skips the report.

The report opens in your browser when possible. The chat also links to the local file. It works
offline and stays outside your project in a temporary directory. Save a copy if you want to keep it.

## After delivery

If you like the workflow, GSD can offer to adapt this project's `AGENTS.md`, `CLAUDE.md` or
local testing and verification guidance. It shows the exact files and proposed edits first.
Approving the work leaves these files alone. Only separate approval of the proposed changes
lets GSD apply them.

## Limits and recovery

The scope, routing and approval rules are guidance for the agents. Workers keep their normal tools. Worktrees keep edits apart. They
are not a permissions boundary. Host instructions, integrations and local permissions
still apply. Keep backups. A multi-file save can stop partway through. If it does,
preserve the temporary copies and compare them with each destination before retrying.

| Situation | What to expect |
| --- | --- |
| No separate worker is available | The main agent does the work and tells you it had no independent review. |
| A suggested model is unavailable | The coordinator picks a capable alternative unless you required that model. |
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
