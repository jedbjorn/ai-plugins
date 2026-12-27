# GSD

**Claude Code, ChatGPT desktop and Codex · macOS, Linux and Windows**

Agree on a result once. One agent does the work. A second checks it against the same brief.
Answers come straight back in chat. You see file changes before they're merged or saved.

[Try the example](https://jedbjorn.github.io/ai-plugins/#gsd) · [Guide](https://jedbjorn.github.io/ai-plugins/gsd.html) · [Verification and recovery](REFERENCE.md)

## Copy and paste into your agent

```text
Install GSD from https://github.com/jedbjorn/ai-plugins in this app. Follow docs/agent-install.md and verify it.
```

That’s the whole setup. Your agent checks the package on throwaway files. Use a local session
that can start independent agents. If your app loads new plugins at chat startup, GSD will be
available in your next conversation. On Windows, use the desktop app. CLI support is partial.

## First use

Try this in a fresh conversation.

> Use GSD. In “Alex meets the team on Monday at 9 in Room A.” change Alex to Sam, Monday to
> Friday, 9 to 10 and Room A to Room B. Preserve every other word. Include a one-line summary.

Expect **Sam meets the team on Friday at 10 in Room B.** and a separate summary. The reviewer
compares the two sentences. That finishes the task. You can ask for changes at any time.

## For code

> Use GSD to add CSV export to the reports page. Follow the existing export code and add tests.

For Git edits, the worker normally gets a worktree on a new branch. It uses its normal tools. Your checkout
stays as it is until you accept. GSD pushes or opens a pull request only when you ask.

## How GSD decides what to check

The [coordinator](skills/coordinator/SKILL.md) chooses available agents with the
[routing guide](skills/coordinator/references/routing.md). You can leave the details to it.

1. [Planning](skills/planning/SKILL.md) defines the result, what must stay unchanged and what
   evidence matters. A text edit might need only a comparison.
2. [Implementation](skills/implementation/SKILL.md) chooses the approach and checks the change.
3. [Review](skills/review/SKILL.md) compares the work with the brief and uses existing test results.
4. [Repair](skills/repair/SKILL.md) targets concrete findings. The reviewer rechecks the patch
   and its direct effects.
5. [At a checkpoint](skills/checkpoint/SKILL.md), GSD covers any gaps in the review. The first
   review can be the last. Full tests and live verification happen only when needed.

## For other files

Outside a repository, workers get copies of the files you name. On approval, GSD checks that your
originals haven't changed, saves the named outputs and removes the copies. This uses Python 3.9 or
later. Worktrees and copies keep edits separate. They do not restrict access to your account.

## At delivery

If the work drifted from the brief or check plan, delivery includes a [local HTML report](skills/coordinator/references/delivery.md)
showing what happened, how it was handled and what remains open. GSD links the temporary file
and opens it in your browser when possible. No drift means no report.

## After delivery

If you like the workflow, GSD may offer to adapt [local project guidance](skills/project-guidance/SKILL.md),
including testing and verification rules in `AGENTS.md` or `CLAUDE.md`. It shows you the exact edits
and waits for separate approval before changing anything.

## Codex

Use your usual profile, connected apps and MCP servers. GSD works with your existing
permissions. If an earlier version started a separate session, keep any unfinished work
there and [upgrade from your normal app](REFERENCE.md#upgrading-from-01).

[Communication standards](templates/communication.md) are available on request. Installation
leaves project instructions alone.

[Source](https://github.com/jedbjorn/ai-plugins/tree/main/plugins/gsd) · [Report an issue](https://github.com/jedbjorn/ai-plugins/issues) · [Apache 2.0](LICENSE)
