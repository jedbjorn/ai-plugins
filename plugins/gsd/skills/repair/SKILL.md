---
name: repair
description: GSD coordinator stage for triaging findings, requesting a small correction and scoping re-review.
---

# Resolve findings without restarting review

Decide disputed cases from the brief and evidence. Drop speculation, preferences and unrelated
cleanup. Missing tools call for an alternative check or a disclosed gap. Never ask the user to
referee agents.

Group demonstrated misses, prohibited changes and regressions into one narrow request. Give the
worker the affected version, evidence, expected behavior and what to preserve. Reuse the reviewer
to compare the patch with the preceding draft. Keep valid results. Reopen only on new evidence.

If a defect persists, identify why and try one different in-scope fix when feasible. No progress?
End that loop, preserve the best safe work and finish unaffected items. Report any unmet requirement.
Count repairs across the task. Four is the ceiling, including late failures. Never reset it for
a new agent or stage. Keep a short note of actual drift and the response for delivery.
