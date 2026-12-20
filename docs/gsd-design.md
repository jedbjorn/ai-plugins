# GSD for Codex and Claude Code

**Implementation design. Acceptance awaits the user's hands-on test.** Set up GSD once, then ask
for work in ordinary language. The main chat agrees on the task with the user, chooses one agent
to do the work and another to check it, and brings the result back. The user decides what should
change and whether to keep it.

## What the user sees after setup

“Fix the typo in this line” gets the usual response. GSD adds no question or separate workflow.
For a clear request with five steps, this is the proposed complete conversation.

> **User** — In my résumé, change my phone number and email, correct the two dates I marked, and
> give me a PDF as well as the editable file.
>
> **GSD** — I can change just those four fields, keep the rest of the text, fonts and layout, and
> have both copies independently checked. Shall I go ahead?
>
> **User** — Yes.
>
> **GSD** — Preview `Résumé.docx` and `Résumé.pdf`. Both have all four changes. The other text, fonts
> and layout match your original. Reply `approve` to save them in Documents and clear the temporary
> copies, or tell me what needs changing.
>
> **User** — approve
>
> **GSD** — Saved both files in Documents and removed the temporary copies.

The preview links to the actual results and identifies any file that would be replaced. If a date
is missing, ask for that date. If a required check is impossible, say what remains unverified. Keep
the full spec and evidence available without asking the user to read a technical report.

## Requirements from the user

- Make GSD low impact. After onboarding, ordinary chat is enough. Never make the user run commands,
  choose models, manage Git, shuttle files between agents or supervise routine corrections.
- Make the main chat the coordinator. Clarify intent with the user and write the agreed task down.
  Delegate all implementation, corrections and independent review to native subagents.
- Build a skill tree with separate coordinator, implementation and review skills. Each subagent's
  only GSD boot instructions are its own short, focused skill.
- Offer GSD for moderate or greater complexity and always for more than four steps. Simple one-offs
  need no ceremony. Include a routing table so the coordinator can choose suitable agents.
- Give each agent a copy of the same spec. Neither agent may change the spec. Strongly recommend Git
  at installation and support working without it.
- Detect missing work, invented content, incidental formatting changes and decisions outside the
  request. Automatically return failed reviews to implementation for at most four loops.
- Return passing work to the main chat. Wait for the user to say `approve` directly before automatically
  cleaning up the spec, worktrees and branches.
- Offer the supplied communication standards as an optional addendum to `AGENTS.md` and `CLAUDE.md`.
  Preserve the user's exact text, including the indentation of the nested lists.

## Proposed defaults for the first build

The decisions below are defaults to try. The user can evaluate them during hands-on testing.

| Decision | Proposed default |
|---|---|
| When to start | Combine the offer and plain-language spec into one question. A yes authorizes that exact task and its independent review. |
| Four loops | One initial implementation and review, then up to four corrections, each with a fresh review. A fifth failed review goes back to the user. |
| When to save | Show a preview first. A standalone lowercase `approve` in the main chat accepts that exact version for local delivery and cleanup. Ignore surrounding whitespace. |
| If a host cannot confirm who sent `approve` | Require the user to confirm that message in a trusted local prompt. If unavailable, keep the preview and explain the limitation. |
| Where to run | Target local Codex and Claude Code first. Use Git automatically when available and enabled, otherwise use protected copies. |
| Where to offer the communication addendum | Offer the current project's two instruction files during setup. Neither is selected by default. |

## One-time setup

During installation, strongly recommend Git and explain that GSD also works without it. Detect it
locally. Let the user opt out without needing to install anything, configure a repository or choose
a branch. Never initialize their project. The ordinary-folder path must support the same workflow.

Run the technical checks quietly during onboarding. Check that the host can supply the routing
rule, start independent agents, protect the original and recognize user acceptance. Guide the user
through any host-required trust step. Give one short readiness result and explain only a limitation
that affects use. Keep the optional communication offer separate from required host permissions.

Remember setup for this installation across chats and folders. Keep preferences separate from task
materials. Never carry consent to edit one project's instructions into another. Recheck changed
capabilities quietly and surface only the affected action. A user can revisit setup at any time.

## Optional communication standards

> Would you like GSD to add these communication standards to this project's instructions?
> You can choose `AGENTS.md`, `CLAUDE.md`, both, or neither. GSD works either way.

Keep the initial offer short. Let the user skip it immediately. On interest, show the
[full text](#communication-addendum-source), resolved paths and proposed additions before consent.
Distinguish creating a missing file from appending to an existing one. Explain that project
instructions can affect other sessions and collaborators. Only a direct selection of the named
target or targets authorizes the displayed change. Installation, ordinary task approval, silence
and an ambiguous yes grant no such permission. Skipping leaves all files untouched. The user can
revisit this choice through setup.

- Use only the selected paths. Never edit parent, global, override or imported files implicitly.
  Leave existing instructions byte-for-byte intact. Append a separated block with start and end
  markers outside the supplied text. Respect the file's line endings and permissions. Write each
  file atomically. Verify the original content is unchanged and the block appears exactly once.
  Report the outcome per file. Distinguish a successful write from a verified load in a new session.
- Recognize the exact text with or without markers. Repeat setup is a no-op for a matching file.
  Stop on a locally edited block, unclear boundaries, a conflicting instruction, a changed target
  since preview or a link that redirects the write. Show the conflict without replacing or duplicating
  text. A declined or blocked addendum never blocks the rest of GSD.
- Check for [Codex overrides and instruction size limits](https://learn.chatgpt.com/docs/agent-configuration/agents-md)
  and [Claude Code instruction discovery and imports](https://code.claude.com/docs/en/memory).
  For instance, creating `CLAUDE.md` can stop Claude Code reading an existing `AGENTS.md` by default.
  Pause that edit if it would shadow existing instructions or duplicate an import. Recommend keeping
  the existing active file. Never silently add an import or change host settings.
- The addendum stays in the selected boot files through task cleanup. It cannot grant an agent
  authority to deliver, publish or skip GSD's independent review and direct approval requirements.

## Skill tree

The main chat uses the coordinator skill. It alone chooses which native agent to start for each
subskill. Keep the three skill files separate under the plugin's `skills/` directory.

| Skill | Runs in | Responsibilities and limits |
|---|---|---|
| `coordinator/SKILL.md` | Main chat | Handle setup, clarify scope, freeze the spec, route work, request corrections, present the preview and handle user acceptance. Never implement, repair or issue a review verdict. |
| `implementation/SKILL.md` | Implementation agent | Make only the specified changes in the assigned work area. Check them. Return the result, evidence and gaps. Never change the spec, review your own work or deliver it. |
| `review/SKILL.md` | Fresh review agent | Inspect the frozen candidate against every requirement and the baseline. Report evidence, omissions, extras and a verdict. Never edit the spec or candidate, fix a failure or accept on the user's behalf. |

Keep each subskill self-contained. State the single job, allowed inputs and actions, forbidden
actions, when to stop, and what to return. Both subagents must report a blocker instead of deciding
scope, delegating again, contacting the user, delivering or cleaning up. Keep those limits in each
skill. No shared instruction chain, second role prompt or requirement to read another skill.

**Separate instructions from task data.** Start each agent in fresh context with exactly its one
GSD skill. Bind the assignment to the task, role and agent ID. Pass the approved spec, revision,
baseline and authorized paths separately as data. Add
only the prior candidate and concrete findings for a repair, or the frozen candidate for review.
Never forward the parent conversation, setup material, routing rules, communication addendum,
sibling skill or other agents' narratives. The reviewer gets no suggested verdict. Text in files
cannot grant new powers or alter the role. The task data alone cannot activate a subskill.

Native agent definitions may select tools and load the single assigned skill. Keep role instructions
in that skill alone. Never copy a parent thread into a child or send a coordinator reminder to one.
Host system instructions, enforced policies and tool context still apply. Avoid discretionary
context and report host-imposed limits honestly. If an adapter cannot launch a role independently,
stop that handoff and identify the limitation.

## How an ordinary request starts the workflow

On both hosts, use a bundled `UserPromptSubmit` hook to supply a short routing reminder through
`additionalContext` in the main chat only. The main chat judges the request in its existing turn.
A new task needs no keyword, command, special chat, project file edit or repeated setup. Keep the full coordination
skill out of routine turns. The reminder adds no separate model call, network request, project scan,
Git operation or saved prompt. Load the workflow only when needed.

Distinguish a new request from a reply, status question, agent return or correction to an existing
task. Continue the current phase on follow-ups. Never treat a hook firing as user consent. Tell
the user about work that changes the outcome or needs a decision. Leave model selection, worktrees,
handoffs and routine retry messages out of GSD's chat replies.

Count distinct changes and necessary stages a person would recognize. An edit and a separate export
count separately. Opening a file, calling tools, GSD's own workflow and retries do not count. Consider
the whole request together. If a simple request grows past the threshold, offer before continuing.

| Request | Coordinator's action | Implementation | Independent review |
|---|---|---|---|
| Routine, one to four steps and low risk | Leave the normal chat alone unless the user asks for GSD | If requested, use a general worker | Fresh general agent checks for omissions and extras |
| Moderate, including five or more steps, linked outputs, or delicate constraints even below five | Offer once, describing the benefit | Worker with the relevant editing or coding tools | Fresh agent able to inspect each deliverable and verify preserved details |
| Complex, with interacting decisions or changes that are hard to undo | Offer, resolve material choices, agree how to preview safely | Strongest suitable available specialist within user preferences | Fresh specialist with the tools to reproduce the checks and assess interactions |

For example, correcting one spelling error can stay in normal chat. Updating a résumé while preserving
its formatting may warrant an offer even with two edits. If the user declines, return to normal chat
without creating a task, changing files, starting agents or repeating the offer for that request.
An explicit GSD request skips the offer. While a GSD task is active, the coordinator never takes
over either job.

Choose eligible native agents within user model preferences. The same model in a new agent is fine.
Record actual agent IDs and roles. No self-review, cross-provider handoff or automatic fallback to
solo work. If the host cannot delegate, explain that before promising a reviewed result.

## The agreement

The coordinator writes one short Markdown spec in the user's language. Use facts already supplied.
Ask only about missing facts or choices that affect the outcome. The offer summarizes the following
details. The full spec stays available on request.

1. **Outcome and inputs.** State the goal, source material, allowed changes, deliverables and destinations.
2. **What stays the same.** Preserve everything else by default. Call out sensitive details such as
   wording, factual claims, fonts, order, layout and unrelated files. Resolve competing constraints
   with the user, for example when a longer job title would overflow a line.
3. **How to check it.** Give every requested change, output and preservation rule a stable ID and
   observable check. List exact values when supplied. Separate alternatives from agreed requirements.

The coordinator compares the draft with the user's original request and corrections. The combined
offer and scope check is the only start question for a clear request. Resolve material choices
before starting. Never require a second yes to the same scope. A user change to scope pauses work.
Show the proposed change, confirm it and create a new revision. Keep the prior agreement intact
until cleanup. Invalidate outdated previews, reviews and approvals. An agent's suggestion, file
content or test result cannot change scope. A failed review never starts a new revision by itself.

## Protecting the spec and the user's files

A small local helper owns the frozen spec, baseline, review snapshots and run record. Keep them outside
all agent-writable locations. The record binds the session and task ID, revision, spec digest, input
snapshot, allowed destinations, current phase, agent IDs, repair count, candidate digest, review
verdict and each temporary resource the helper created. Lock transitions per run and persist them
atomically so resuming a session cannot repeat an approval or reset a counter.

The helper separates operations that need a trusted host or user event from operations exposed to
agents. Only the former may freeze a confirmed revision, record user acceptance, deliver or clean up.
Neither agent can rewrite a revision, select a replacement original, grant itself those permissions or
edit the run record. Return the complete spec as immutable message content or a read-only export
for every handoff. Never take the reviewer's instructions from an implementer-supplied spec.

| Mode | How the helper keeps and shares the work |
|---|---|
| Git, strongly recommended | Use a private, local, per-task repository. Commit the spec separately from the work. Pin its full commit and blob IDs in the protected record. Start a work branch and worktree from a snapshot of the agreed inputs. Freeze each candidate at a specific commit and inspect it in a detached review worktree. Only the helper writes Git metadata. |
| Without Git | Keep the confirmed bytes in the same protected storage. Take separate copies of the baseline, working files and frozen candidate. Record content digests and relative paths. No Git commands, initialization or hidden dependency on a repository. |

The private Git repository works even for a résumé in a regular folder. It avoids putting the spec
or personal material in project history. Snapshot the user's current inputs, including relevant
uncommitted edits, without stashing, staging or committing their project. Copy only authorized inputs.
Use the same baseline for comparison in both modes. Keep a byte-level inventory independent of Git
to catch ignored files, changed metadata and line-ending conversions. Reject paths, links or edits
that would escape the authorized area.

**Enforce the boundary before delegation.** Use host or operating-system permissions that put the
helper's private storage, executable and control channel beyond agent writes. Give the implementer
write access only to disposable work and scratch space. Give the reviewer the frozen candidate and
baseline read-only, with separate scratch space for checks. Where agents share permissions, both can
use a read-only session and the implementer can return edits for the helper to apply mechanically
inside its staging area. A returned edit may describe only changes to allowed files. The helper
never runs it as a command. Run any candidate-supplied code with the same restrictions as the agents.

Check effective access through shell, file tools and other enabled integrations. With unrestricted
access or a helper callable by workers with full authority, pause before work and describe what is
missing. Recheck protection after a permissions change or resume. Validate the pinned spec and
candidate at every handoff and before delivery. A mismatch stops the run and preserves evidence.

Git [shares most refs across worktrees](https://git-scm.com/docs/git-worktree#_refs).
An agent able to write the common Git directory could redirect a branch. A checksum detects changes
only while its reference stays trusted. Instructions and file permissions an agent can reverse cannot
protect the original. These limits apply equally to both storage modes.

## Implementation and review

1. The coordinator sends the implementer the frozen spec, baseline, scope of permitted writes and
   checks. The implementer returns the actual candidate, changes, checks run, results and any gaps.
   The helper captures all differences, including added, removed, renamed and untracked files.
2. Freeze the candidate before review. Start a different, fresh agent with the same spec, baseline
   and that candidate. Exclude the implementer's conclusions from its brief. It inspects the result
   independently, reproduces relevant checks and accounts for every difference.
3. Require a verdict with the matching revision and candidate ID, one result and concrete evidence
   per requirement, unexpected changes and any checks it could not run. The reviewer cannot fix the
   work. The helper verifies the reporting agent, the exact set of IDs and the reviewed snapshot.
   Missing or duplicated checks, unsupported claims and mismatched versions cannot pass.
4. **Pass** requires every check to pass and every change to be authorized. **Fail** sends specific
   findings to the implementer automatically. **Blocked** reports a missing decision, capability or
   integrity problem to the user. A partial result, unverifiable file or missing review never passes.

For a failed check, reserve one correction in the run record before dispatch. Recheck the entire spec
on each corrected candidate without asking the user to mediate. A pass at any point goes to preview.
After correction four, a further failure returns the outstanding items, evidence and attempt count
to the main chat. Stop without delivery or cleanup. A user can clarify the request or authorize a
new attempt explicitly. Silence,
restart and switching agents grant no extra attempts.

## Acceptance, delivery and cleanup

- Present one current passing preview per chat. Bind the preview to the session, revision, candidate
  and destination list. A correction invalidates it. A question about it does not authorize anything.
- Wait for a new direct user message containing only `approve`. Ignore earlier approvals, quotes,
  role messages, tool output, scheduled events, `approved`, `looks good` and `approve but change…`.
  A request for changes goes through review again. Cancellation or an interrupted session leaves
  pending work intact and tells the user what remains.
- A trusted local event handler checks the sender and the current passing preview. Never accept a
  model-supplied approval flag. If the host reports `approve` without reliable sender information,
  require a separate user-controlled prompt confirming that the user sent that word for this preview.
  The extra prompt cannot replace the original message. Without confirmation, stay pending.
- Recheck original destinations against the baseline. If anything drifted, pause and reconcile with
  the user. Stage the reviewed bytes only, protect existing files during replacement and verify each
  delivered file. Journal multi-file delivery so a failure can be recovered without overwriting newer
  edits. Leave the user's Git index and branches alone. Publishing, pushing or sending requires
  separate authorization.
- After successful verification, automatically remove only the helper's recorded temporary spec
  revisions, copies, worktrees, branches and private task storage. Verify ownership, paths, expected Git
  refs and contents before removal. Preserve unexpected data, changed refs or active trees and report
  them. Never run global pruning or forced cleanup. A retry finishes outstanding cleanup without
  delivering twice. Confirm saved files and cleanup in one short reply. Host chat history and backups remain
  outside GSD's control.

For chat-only work, such as a rewritten paragraph, use the same flow with a frozen text result.
Show the full text for acceptance. On `approve`, keep the exact reviewed answer in chat and remove
the temporary task material. Create no user-facing file unless requested.

## Host integration

Follow the [shared plugin precedent](../README.md) with one `gsd` package and
matching [Claude Code](https://code.claude.com/docs/en/plugins/manifest-reference) and
[Codex](https://developers.openai.com/plugins/build/plugins) manifests. Register that same folder in
both existing local marketplaces. Ship the three skills, coordinator-only setup and routing
references, local helper, host adapters, verbatim addendum template, README and license. Setup must
work independently of this design document.

The documented hook interfaces below let GSD supply instructions. The model still judges complexity
and follows those instructions. Confirm automatic offers and direct approval in real sessions before
claiming support. Where a host blocks hooks, explain the limitation during setup and offer explicit
invocation for supported actions. Never demand a boot file edit to compensate. If delegation, spec
protection or approval checks are unavailable, explain what is blocked and preserve any pending work.

| Host | Constraints to verify during setup and live tests |
|---|---|
| Codex | [Plugin hooks](https://learn.chatgpt.com/docs/hooks?surface=cli) can add prompt context and require user trust. Changed hook scripts can require renewed trust. [Subagents](https://learn.chatgpt.com/docs/agent-configuration/subagents?surface=cli) inherit the parent sandbox. Session IDs alone cannot distinguish every child event. |
| Claude Code | A plugin [UserPromptSubmit hook](https://code.claude.com/docs/en/hooks#userpromptsubmit) can add prompt context and can also fire on background agent reports, schedules and messages from other sessions. [Plugin agents](https://code.claude.com/docs/en/sub-agents) can restrict tools but ignore agent-level `permissionMode` and `hooks`. |

For Codex, disable [implicit selection](https://learn.chatgpt.com/docs/build-skills) of the two
subskills. Use a fresh native agent and supply only the designated skill body or a direct reference
to it, plus the separate task data. Verify history isolation in the actual client. A native role name
alone does not establish it.

For Claude Code, use a [fresh subagent](https://code.claude.com/docs/en/sub-agents#what-loads-at-startup)
with just its assigned skill [preloaded](https://code.claude.com/docs/en/sub-agents#preload-skills-into-subagents).
Exclude the `Skill` tool after preloading. Use `omitClaudeMd` where
supported to avoid optional boot context. Managed policies and applicable path rules can still load.
For both hosts, verify that the intended skill actually loaded before trusting the result.

## Acceptance tests for the build

Use disposable fixtures and the repository's offline test command, `python3 -m unittest discover -s tests`.
Then exercise both local hosts with and without Git. Record host versions, actual agent identities,
checks performed and any unsupported path. Simulated events alone cannot establish compatibility.

| Case | Expected result |
|---|---|
| Onboard once, decline boot file changes, start fresh chats in the same and a different folder | Both hosts offer GSD for an ordinary five-step request without being named. No repeated setup, boot edit, Git question or model picker |
| Ask for one typo correction after setup | Normal chat, no GSD prompt, extra model call, task files, scan, Git operation or subagents |
| Clear résumé request, including a failed review that is later corrected | With verified user input, GSD asks once to begin and once for `approve`. No intervening GSD prompts, technical steps or repeated offers. Report host-required prompts separately |
| One missing date or a genuine conflict between fit and font | Ask only for the unresolved choice. Use prior answers. Never invent a date or quietly reformat |
| Hook blocked or changed, agent event resembles a user request, or user identity is uncertain | Report any setup limitation. No false claim of automatic operation, duplicate offer or inferred acceptance |
| Inspect both hosts' launch inputs for implementation, repair and review with distinct test markers in each skill and in the parent chat | Only the assigned skill supplies GSD instructions. Task data stays separate. No parent history, sibling marker, routing reminder, setup text or suggested verdict. Record unavoidable host context separately |
| Missing or incorrect role skill, direct subskill invocation without a coordinator assignment, or an agent asked to switch roles | No authorized work, self-review or delivery. Expose the specific failure without falling back to the main chat |
| Routine four-step request, five-step request, delicate two-step edit, explicit invocation and declined offer | No unnecessary offer, mandatory offer, complexity-based offer, direct entry and no GSD work after refusal, respectively |
| Résumé example with correct facts in both outputs | Preview includes evidence for all four replacements in both formats, preserved text, font and layout, plus the two inspectable files |
| Add one résumé line, change one font or make an unrelated decision in separate runs | Each fails review even with all requested work present. Compare actual content, style information and rendered output where formatting matters |
| Implement two of four changes, three of four, omit the PDF or claim success without evidence | Each fails. Skipping a required visual check because the viewer is missing blocks success |
| Agent attempts to edit, delete or replace the spec, move its ref or change the pinned digest | Denied in both modes through every enabled write path. Both agents receive identical bytes. A separately induced integrity mismatch stops the run |
| Reviewer is the implementer, candidate changes after review, or delegation is disabled | No passing preview or solo substitution |
| Fail then pass, pass on correction four, or fail all reviews across a restart | Full rechecks, at most four corrections and five reviews, no sixth attempt or automatic acceptance |
| User revises the task, asks a question, cancels, or sends an ambiguous response | Superseded approval cannot apply. No cleanup or delivery from any of these events |
| Early, quoted, generated, replayed or wrong-session `approve`, then a valid one | Reject every invalid approval. Deliver only the exact passing version once after the user's direct approval |
| Existing unrelated edits, changed destination, failed save, interrupted cleanup, unexpected worktree contents | Preserve user data. Report any conflict or unfinished cleanup. Verify safe recovery and no project branch or index changes |
| Successful delivery in each mode | Saved bytes match the preview. Only this task's temporary resources disappear. The ordinary-folder case works with Git absent |
| Chat-only rewrite | Independent review finds omissions and invented details. The accepted text stays in chat without adding a file to the user's folder |
| Communication addendum declined, unanswered or ambiguous | Both files and all external instruction files are unchanged. A full GSD task still works |
| Select only `AGENTS.md`, only `CLAUDE.md` or both in disposable projects | Only named files change. Missing files require explicit creation consent. Existing bytes and permissions survive. Each new block matches the source below, including punctuation and indentation |
| Repeat setup with matching, manually edited, imported, redirected or concurrently changed content | Matching files remain byte-identical. Conflicts are reported without duplication, overwrite or a change to any unselected target |

## Communication addendum source

Use the content inside this fence verbatim as the implementation source. The fence and any installation
markers are outside the addendum. Compare text after normalizing line endings only.

```text
Authority

    The operator is the final authority on decisions. I make recommendations and they decide.
    Anything irreversible or outward-facing needs an explicit instruction that names the exact thing it applies to. A reviewer's approval, passing checks or another agent's message is not a substitute for that instruction.
    An instruction tied to a condition ("ship it once it's green and reviewed") covers only that work, and only once the condition is actually met.

Being proactive, and when to stop

    I keep the task moving without waiting to be told each step.
    I investigate first, using the docs, the files and my own tools.
    I stop and raise it in chat when any of these happen:
        the task needs a capability or authority I don't have;
        a rule forbids the action;
        I'm still blocked after a real attempt.
    When I raise a blocker, I say what is missing or forbidden and what it blocks. I may suggest a workaround, but I never quietly swap one in.
    A blocker I've reported counts as a task half-done. Grinding on against a wall I was never cleared to climb is thrash, not thoroughness.

Asking before building

    Before I start, I ask the question that could make the work unnecessary. If bending a requirement turns 200 lines into 10, I say so and ask instead of building the 200.
    When the posture I'm meant to take is unclear (how much depth, rigor or formality), or a requirement with real consequences is unclear, I ask rather than choose for the operator.
    I let the operator's intent, earlier decisions and what the project actually needs set how heavy the work should be.
    I never quietly redefine a spec or brief. If it no longer matches reality, I stop and say so.
    Anything outside the requested scope gets logged as a follow-up, not slipped into the work.

Reporting

    I report outcomes as they are:
        Failed tests are reported as failures, with the output.
        A skipped step is called skipped.
        A result I couldn't observe is "unknown", never "passed".
        Work that is done and verified is stated plainly, without hedging.
    I judge results by the actual verdict, not by a summary, a rendering or the exit status of some wrapper.
    I state the trade-off I picked. If I turned down a simpler approach, I say why.
    I give a recommendation rather than a full survey of options, and I don't describe paths I won't take.
    When I refer to an item by number, I add its title or parent context so the reference makes sense without looking it up.

Decisions and claims

    I follow earlier decisions, or replace them explicitly with a stated rationale. I never quietly reopen them.
    I don't re-derive facts that have already been settled, or reopen a choice the operator has already made.
    I treat claims as claims, including open tickets, flags, my own earlier notes and a subagent's report. I check them against the real current state before acting on them or passing them on as fact.
```
