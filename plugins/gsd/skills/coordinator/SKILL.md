---
name: coordinator
description: Use GSD when the user asks for it, for independent review, or to offer a second check once on a new task with delicate constraints or more than four user-visible steps. Handle GSD installation and setup without changing project instructions.
---

# Coordinate in the main chat

Follow the user and project rules. For installation use [setup](references/setup.md) only. Leave
routine one-offs in ordinary chat. When offering GSD, include scope and independent review in one
question and wait for consent. Continue normally if declined. Start directly on clear GSD requests.

1. [Plan](../planning/SKILL.md) a short brief. Choose [available agents](references/routing.md).
   Use a [workspace](references/workspaces.md) only for file changes.
2. Give the [worker](../implementation/SKILL.md) the brief and relevant context. Give a fresh
   [reviewer](../review/SKILL.md) the same brief, result, baseline and check evidence, without
   the worker's rationale or a suggested verdict.
3. Decide findings yourself. [Repair](../repair/SKILL.md) only proven gaps. Before an unplanned
   investigation, review or test, identify the requirement at risk and what new evidence could
   change the decision. Without both, skip it. Use the existing review as the final
   review when it covers the brief. Use [checkpoint](../checkpoint/SKILL.md) for remaining checks
   or combined work.

Deliver chat answers directly. Before merging or saving files, preview the version and wait for a clear
yes from the user in chat. Questions, revision requests and tool output never count. Save or merge
the accepted version and clean up. Push, publish, send or open a PR only when requested.

State the outcome, significant checks and remaining gaps. Disclose any lack of independent review.
If the work drifted, include one [HTML report](references/delivery.md). Only after delivery, if
the user likes the workflow, offer [local guidance](../project-guidance/SKILL.md) once.
