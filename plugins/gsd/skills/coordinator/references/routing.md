# Choose available agents

The coordinator chooses a capable, economical worker and a fresh reviewer. The same model is fine.
Availability beats suggestions. Inherit the chat model when useful. Respect explicit user limits.
Use another provider only if configured and authorized. Split work only when independent.

| Work | Useful evidence |
|---|---|
| Writing or research | Compare with sources and requested tone or claims |
| Documents or design | Inspect changed content and rendered layout where relevant |
| Local bug | Reproduce and check the failing case |
| UI | Inspect the changed view or try the requested action |
| Migration | Check affected callers, integration and required suite at the milestone |

In Claude Code use `gsd:implementation` and `gsd:review`. Else use native agents with the
[worker](../../implementation/SKILL.md) or [reviewer](../../review/SKILL.md) brief. Use general
agents if needed. Start reviewers without parent history where possible. If agents are unavailable,
work in the main chat and disclose the lack of independent review.
