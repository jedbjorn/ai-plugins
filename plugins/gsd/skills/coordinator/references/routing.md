# Routing

Starting points. The main agent decides, and the user's preferences win. Combine rows, skip steps or
choose something else when the task calls for it.

## By task

| Task | Who does it | Workspace | Useful check |
|---|---|---|---|
| Question, typo or routine one-off | Main chat, no GSD | None | A quick look |
| Exact wording or a few text edits | One worker, light model | Chat or copy | Fresh reviewer compares before and after |
| Documents and linked exports | One worker with the right file tools | Copy | Reviewer opens every output and checks layout |
| Small code fix | One worker, everyday model | Worktree | Reviewer reads the diff and runs the relevant tests |
| Feature across several files | One worker, everyday or strong model | Worktree | Reviewer runs tests and build, and tries the feature |
| Bug with an unclear cause | One strong worker. Reproduce it first | Worktree | Reviewer confirms the failure before and the fix after |
| Refactor or migration | Strong model plans. One worker, or several on separate parts | Worktree each | Full tests, callers and unchanged behavior |
| UI or visual work | Worker with a browser or screenshots | Worktree | Reviewer looks at the rendered result at several sizes |
| Several independent pieces | One worker each, in parallel | Worktree each | Review each piece, then the combined result |
| Security, data loss or hard to undo | Strong model. Settle the key choices with the user first | Worktree | Strong reviewer, and a second one if it's worth it |
| Research or codebase exploration | Light or everyday model, read-only task | None | Check the claims the decision rests on |

Offer GSD once when a task has delicate constraints or more than four user-visible steps. Reconsider the
route if the scope grows or a worker gets stuck.

## Model suggestions

Checked December 2026. Use what is available and current. If you have no reason to choose, let the worker
inherit the main chat's model.

| Work | In Claude Code | In Codex | Others to consider |
|---|---|---|---|
| Light, mechanical | Haiku, then Sonnet | Luna, then Sol | DeepSeek V4.1 Flash, a small Qwen |
| Everyday coding | Sonnet, then Opus | Sol, then Astra | Kimi K3.1 Pro, GLM-5.4, Qwen4-Max |
| Hard or wide-reaching | Opus | Astra | The other host's strongest model |
| Visual | Opus, then Sonnet | Astra, then Terra | |
| Review | Opus in a fresh agent | Astra in a fresh agent | The other host's strongest model |

A reviewer from another model family can notice different mistakes. The evidence is mixed, so treat it as
an option. A fresh reviewer on the same model is fine.

Native subagents use the host's own provider. Other models need a gateway the user already has, or a
separate CLI run in the worktree, such as `codex exec` or `claude -p`. Use one only if it's already set up.
Code sent that way goes to another provider, so check that the user is happy with that first.

## Starting workers

- **Claude Code:** Agent with `gsd:implementation` or `gsd:review`. Set `model` if you want something other
  than the default. Any other suitable agent type works too.
- **Codex and ChatGPT:** a native subagent with the [implementation](../../implementation/SKILL.md) or
  [review](../../review/SKILL.md) skill. Start reviewers without the parent history where the host allows it.

## Fallbacks

| If this is missing | Do this |
|---|---|
| The suggested model | The next one, or inherit the main chat's model |
| A GSD agent type | A general worker, with the role skill's text in its brief |
| A worktree | See [workspaces](workspaces.md) |
| A tool the check needs | Check what you can and report the rest as unverified |
| Subagents | Do the work in the main chat and say it had no independent review |
| Progress after a couple of rounds | A stronger or different model, a smaller piece, or a question to the user |
