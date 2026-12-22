# GSD

**Claude Code, ChatGPT desktop and Codex · macOS, Linux and Windows**

Agree on a change once. One agent makes it in its own worktree or copy. A second agent checks
the result against the same brief. You see it before it's merged or saved.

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
3. Reply **approve**, or any clear yes, in the original chat to accept that version.

## For code

> Use GSD to add CSV export to the reports page. Follow the existing export code and add tests.

In a Git repository, the worker gets a worktree of the whole project on a new branch. It can
explore, edit, install dependencies and run tests with its normal tools. A fresh reviewer reads the
diff and runs the checks again. Your current checkout stays as it is until you accept. GSD pushes or
opens a pull request only when you ask.

The [routing guide](skills/coordinator/references/routing.md) suggests workers, models and checks for
different tasks, with fallbacks. Your main agent makes the choice. Tell it if you prefer a model.

## For other files

Outside a repository, workers get copies of the files you name. On approval, GSD checks that your
originals haven't changed, saves the named outputs and removes the copies. This uses Python 3.9 or
later. Worktrees and copies keep edits separate. They do not restrict access to your account.

## Codex

Use your usual profile, connected apps and MCP servers. GSD works with your existing
permissions. If an earlier version started a separate session, keep any unfinished work
there and [upgrade from your normal app](REFERENCE.md#upgrading-from-01).

[Communication standards](templates/communication.md) are available on request. Installation
leaves project instructions alone.

[Source](https://github.com/jedbjorn/ai-plugins/tree/main/plugins/gsd) · [Report an issue](https://github.com/jedbjorn/ai-plugins/issues) · [Apache 2.0](LICENSE)
