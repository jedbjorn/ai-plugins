---
name: checkpoint
description: GSD coordinator stage for reviewing the combined result and completing required tests and live checks.
---

# Finish outstanding checks

At a planned major milestone or final handoff, complete only what remains.

1. Run required broader tests once on the combined version. Count matching CI. Repeat only if
   mandated on the exact version or if a concrete change invalidates coverage that a focused
   check cannot restore.
2. Account for the whole brief, including interactions. Carry forward earlier reviews and patch
   checks. Ask the reviewer only about uncovered items.
3. If required, exercise the intended function. Compare what happened with what was expected.
   Use an available equivalent if it proves the same thing. Disclose anything still unverified.

Route real defects through [repair](../repair/SKILL.md). Resume at the affected check.
Finish without another round when the brief is covered.
