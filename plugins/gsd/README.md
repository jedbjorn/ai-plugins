# GSD

**Claude Code, ChatGPT desktop and Codex · macOS, Linux and Windows**

Agree on a change once. One agent makes it on a copy. A second agent checks the result
against the same brief. You see the preview before anything is saved.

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

1. Agree on the changes. GSD can also offer a review when a task has delicate constraints or
   more than four steps. It leaves routine messages alone.
2. Check the preview. Expect **Sam meets the team on Friday at 10 in Room B.** and a separate
   summary. Ask a question or change your mind. A revision gets a fresh review.
3. Reply **approve** on its own in the original chat to accept that version.

## For files

The two workers get separate copies of the agreement and the named files. The reviewer
also gets a clean copy of the input. GSD can send findings back for up to four corrections.
On approval, it checks that your originals and the preview still match their recorded versions,
saves only the named outputs and removes the temporary copies.

Use Git for separate worktrees when available. Ordinary folders work too. File work uses Python
3.9 or later. GSD never needs a repository in your project. The agreement and approval are
instructions to the agents. Worktrees keep edits separate but do not prevent access to other files
on the same account.

## Codex

Your normal profile and tools can stay enabled. Standard GSD requires no separate home,
reader profile, special permission settings or local confirmation dialog. The optional
[protected Linux workflow](REFERENCE.md#protected-linux-workflow) retains those checks.
Finish any existing protected task before switching workflows.

[Communication standards](templates/communication.md) are available on request. Installation
leaves project instructions alone.

[Source](https://github.com/jedbjorn/ai-plugins/tree/main/plugins/gsd) · [Report an issue](https://github.com/jedbjorn/ai-plugins/issues) · [Apache 2.0](LICENSE)
