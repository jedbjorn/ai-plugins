# Route by the whole request

Count distinct changes and user-visible stages such as editing and exporting. Exclude tool calls, file opens, GSD mechanics and retries. Reassess before continuing if scope grows. A follow-up continues the existing task. Explicit GSD skips the offer.

| Scope | Offer | Implementation | Independent review |
|---|---|---|---|
| One to four routine, low-risk steps | None unless requested | General worker if requested | Fresh general reviewer |
| Five or more steps, linked outputs, or delicate constraints even below five | Once, with the scope question | Worker suited to the file or code | Fresh reviewer able to verify outputs and preservation |
| Complex interactions or irreversible decisions | Resolve consequential choices and preview safely | Strongest suitable specialist | Fresh specialist able to reproduce checks and assess interactions |

A typo stays in normal chat. Two résumé changes with exact formatting can warrant an offer. Check every requested change in every output, including text, fonts, order and layout.

Choose native agents within user model preferences. Use the same host throughout. A new agent can use the same model. Keep the role skill as its only GSD boot instructions. The single assignment marker from the receipt is its entire task message. Never add child turns or choose a prior agent.

- **Claude Code** — use Agent with `subagent_type` equal to `gsd:implementation` or `gsd:review`, `run_in_background: false`, and the exact marker in `prompt`. Use a neutral short description. These definitions preload one skill and allow Read.
- **Codex** — use spawn_agent with the marker in `message`. Explicitly set `fork_context: false` or, where supported, `fork_turns: "none"`. Use the receipt's exact `agent_type` when present. The dedicated `gsd-reader` profile disables worker shell and patch tools while ordinary editing remains available in the main chat. Choose the suitable model and reasoning depth within the user's preferences. Wait for each result with wait_agent, then close_agent for that ID. If the interface cannot separate history, stop.

When the role ends, consult the helper's `status`. Its next marker can request another fresh implementation carrying only the prior candidate and specific findings, or a fresh independent review. When a launch fails before a worker starts, verify the host reports no such active worker, then use `recover` once for a fresh marker. If role startup, permissions or tooling remain blocked, describe the exact limitation.
