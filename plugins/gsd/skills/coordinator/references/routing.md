# Offer independent review once

Count changes and outputs the user requested. Exclude tools, checks, retries and setup. Reassess
if the scope grows. A small edit with exact legal wording or a delicate layout can warrant an offer.

| Scope | Offer | Implementation | Review |
|---|---|---|---|
| One to four routine steps | Only when asked | General worker | Fresh general reviewer |
| Delicate constraints, linked outputs or more than four steps | Once with the scope question | Worker suited to the files | Fresh reviewer able to verify every output |
| Complex or irreversible decisions | Resolve important choices first | Suitable specialist on a copy | Fresh specialist able to reproduce the checks |

Use one host and honor model and cost preferences. Never start multiple writers. Give each new agent
just its own role and its copy of the task. Keep the agreement verbatim. Set the working directory to
the assigned folder if the host supports it. Otherwise require all operations to use that absolute folder.

- Claude Code can use Agent with `gsd:implementation` and `gsd:review`. Run each in the foreground.
- In ChatGPT or Codex with local agent tools, use a fresh agent with no parent history. Set
  `fork_turns` to `none` or `fork_context` to false if exposed. Wait for the result, then release
  that worker where the host provides a close operation.
- If a named role is unavailable, supply only the contents of the relevant role skill to a fresh native
  worker. The [implementation](../../implementation/SKILL.md) and [review](../../review/SKILL.md)
  instructions are separate. Never send both. No native delegation or no way to separate conversations
  means the independent task is blocked. Explain that limit in a sentence.
