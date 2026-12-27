---
name: planning
description: GSD coordinator stage for clarifying scope, writing the spec and choosing checks before delegation.
---

# Agree on success

Use the request, earlier decisions and project guidance. Choose safe defaults. Ask only for a
consequential fact, decision or permission that only the user can supply. Use native questions,
or A-Lotta (`a-lotta:questions`) for five or more open questions if available. Fall back to a
short batch in chat. Continue independent work.

Give both roles the same brief. A sentence may suffice.

- What should the user receive or be able to do? What must stay unchanged or never happen?
- Which checks does the user, project or actual risk require? Decide whether to add tests, run
  a focused check or skip testing. Reserve any required full suite for a major checkpoint.
- Does the outcome require live verification? If so, name the action and expected result.
  Check tool, access and data availability up front.

Assign each needed check once, including existing CI. Separate requirements from suggestions.
Keep the plan internal unless a decision matters to the user.

> Fit both actions at 360px. Preserve desktop layout and behavior. The worker checks the CSS.
> The reviewer compares the two rendered widths. Existing action tests cover unchanged handlers.
