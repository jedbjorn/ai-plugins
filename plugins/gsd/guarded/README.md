# GSD with protected Linux hooks

This optional edition runs in a separate Linux profile with local confirmation, read-only
workers and lifecycle hooks. For standard GSD on macOS, Windows and Linux, use the
[main installation request](https://jedbjorn.github.io/ai-plugins/#install-gsd).
Never load both editions together.

## Claude Code

Review the [protected hooks](hooks/hooks.json) before enabling them. Start a fresh session
and ask your agent to check GSD. Keep normal permission checks enabled and use the local
confirmation prompt when agreeing to a task and accepting a result.

## Codex

Review the [protected hooks](hooks/codex.json) and
[reader profile](https://github.com/jedbjorn/ai-plugins/blob/main/plugins/gsd/native/gsd-reader.toml)
with your agent. For editing, have the agent install the exact reader in the active profile’s
agents folder. Preserve any conflicting file. This edition uses restricted networking,
workspace write access and an approval policy of never to prevent tool escalation. A read-only
session can work without a reader, with file editing disabled.

The [verification and recovery guide](https://github.com/jedbjorn/ai-plugins/blob/main/plugins/gsd/REFERENCE.md#protected-linux-workflow)
explains the host requirements, active configuration and recovery steps.
