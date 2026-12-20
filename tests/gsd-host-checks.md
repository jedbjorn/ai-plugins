# Historical Linux GSD host checks

These trials cover the 0.1 hook implementation. It now lives exclusively in a
[regression fixture](fixtures/gsd-legacy/README.md) outside the installable plugin. For
GSD on Windows, macOS and Linux, see [native installation and live model checks](platform-checks.md).

**2026-12-20, Linux.** The private CLI trials used Codex 0.179.0, Claude Code 2.1.353,
Python 3.14.10 and Git 2.56.1. Both CLIs loaded the same package from the local marketplaces
in disposable homes. Native lifecycle events and native agent launches drove the installed
helper. A loopback model fixture supplied scripted responses. An isolated virtual desktop
confirmed its own synthetic start and `approve` events through the real local dialog. No personal
account, project or live configuration participated.

## Separate Codex homes and project trust

We reproduced [issue #3](https://github.com/jedbjorn/ai-plugins/issues/3) with the 0.1.0 helper,
including the second failure after removing the duplicate from the inactive home. The 0.1.1
fix passed both stages with the ordinary installation’s server still configured.

On Linux, `python3 -B tests/check_codex_layers.py` installs the local package in a disposable
home and compares it with the installed CLI’s `app-server` response to `config/read`. All eight
cases matched on Codex 0.179.0. They cover both reproductions, inherited and explicit trust,
no trust, an empty marker list and two changes to an MCP server’s enabled state. The check
uses no account or model. The offline unit tests separately exercise the turn record, reader
identity, declarations, project boundaries, linked worktrees and diagnostic paths.

References for this version include the [project loader](https://github.com/openai/codex/blob/def35dcf1e9d26e96d542cbe87d9db15d088cb6b/codex-rs/config/src/loader/mod.rs#L1935),
[Git trust resolution](https://github.com/openai/codex/blob/def35dcf1e9d26e96d542cbe87d9db15d088cb6b/codex-rs/git-utils/src/trust.rs)
and [agent role loader](https://github.com/openai/codex/blob/def35dcf1e9d26e96d542cbe87d9db15d088cb6b/codex-rs/agent-roles/src/loader.rs#L23).

## Observations

| Host and trial | Native implementation IDs | Native review IDs | Observed outcome |
|---|---|---|---|
| Codex, Git, initial | `01a293ca-02cc-7772-ab3c-1c27d26820c3` | `01a293ca-07d8-7af1-b5de-620625da9e21` | An extra word failed review. |
| Codex, correction 1 | `01a293ca-0cc5-7660-85ea-ee78b04dc84d` | `01a293ca-11c7-7c10-977c-f6e44a3e3227` | Extra word remained. |
| Codex, correction 2 | `01a293ca-16fe-7a30-be26-f2da5bbb70ba` | `01a293ca-1c48-7883-8ae1-039ad0252cf3` | Extra word remained. |
| Codex, correction 3 | `01a293ca-2145-7a83-88f8-d36d843c071d` | `01a293ca-265f-7d83-b276-d41576a37ca9` | Extra word remained. |
| Codex, correction 4 | `01a293ca-2b82-7451-bf4e-d3f1b77e5975` | `01a293ca-30a6-7c80-b0ab-19fede120abc` | Passed. Saved the agreed memo and cleared temporary copies. |
| Claude Code, Git, initial | `a5bf607e73bf98367` | `a1894fd070bb727d2` | An extra word failed review. |
| Claude Code, correction 1 | `a4449ef1b03d0dfe0` | `a32e2ddd3cd8ea208` | Extra word remained. |
| Claude Code, correction 2 | `a952b8ce28d259e89` | `a0db9a3d8aa1967e2` | Extra word remained. |
| Claude Code, correction 3 | `a0a07831b6b645432` | `a128791277225bde9` | Extra word remained. |
| Claude Code, correction 4 | `a0e27a1c8161d6f01` | `a3dcecd90fa52616d` | Passed. Saved the agreed memo and cleared temporary copies. |
| Codex, copies, Word and PDF | `01a293cd-33a5-7803-8e91-fa708bf85826` | `01a293cd-4743-73d1-abad-61cbef5b184a` | The reviewer opened all three page images before delivery of both files and cleanup. |
| Codex, copies, file permissions | `01a293d1-904c-75a3-ae31-185fbd6c58a2` | `01a293d1-952c-7d23-af4e-6b9e78200f73` | The native host rejected an attempted worker shell write as an unsupported tool. The ordinary main chat edit succeeded. |
| Claude Code, copies, Word and PDF | `a5bfc83d642350314` | `a3fb2e4272775e553` | The reviewer opened all three page images before delivery of both files and cleanup. |
| Codex, copies, exact replacements | `01a293d2-b498-7251-9321-1dfdafbcaa8b`, `01a293d2-bdee-7d90-9970-b83f101b711e` | `01a293d2-b93b-7d42-94be-7e24b48ab01a`, `01a293d2-c294-7861-9397-d8b697c32720` | The offer displayed Tuesday → Friday. One repair, fresh review, delivery and cleanup completed. |
| Claude Code, copies, exact replacements | `acc949c1a20b4a575`, `a46402abfb9598402` | `ad7cd3c2cc9b20898`, `a081414c72ce18687` | The offer displayed Tuesday → Friday. One repair, fresh review, delivery and cleanup completed. |

Both clients received the main-chat reminder on ordinary prompts and retained setup in new chats.
The test records distinguish the parent marker, routing reminder, each role's boot marker, build
narrative and correction finding. Each child received its own skill and frozen data. Only the repair
received the finding. Neither reviewer saw the implementation narrative or parent marker. Claude's
child exposed only Read. Codex ran in workspace-write mode with approvals set to never, with the
temporary plugin home outside all writable roots. Its dedicated native profile removed shell, patch
and the skill catalog. All ten native waits and closes completed. Both main chats successfully
edited a separate typo fixture without starting GSD work.

The Git fixtures contained the exact communication addendum plus a unique project marker
in AGENTS.md. Claude's workers excluded both. Codex loaded both into all ten worker threads.
The installed CLI had no worker-specific working directory or project-instruction argument.
Setting `project_doc_max_bytes=0` in a disposable native agent profile still loaded them.
Applying it session-wide suppressed the coordinator's project instructions too. GSD leaves
discovery settings intact and discloses the limit at setup and on affected offers.

Without a usable confirmation channel, the tested clients kept previews pending. A synthetic
Codex yes without local confirmation left the task unstarted. A second client could
not overwrite a memo changed after review. The synthetic résumé changed only its phone, email and
two dates. The source and outputs retained their single-page layout, Liberation Sans font and
unchanged heading. The DOCX and PDF page renders showed the same four new values. The separate
Word helper trial exercised both Git and copy storage.

An additional helper run generated actual faulty Word files and corresponding PDFs under
Bubblewrap. Seventeen rendered pages covered a font change, an invented line, an unrelated
heading, two or three of four replacements, and an omitted PDF. Despite a scripted pass
verdict in every case, the helper's exact edit, structure and output checks sent all six
candidates back for correction. The offline suite repeats these file mutations with the
external renderer stubbed.

## Chat, export and recovery regressions

The later CLI trials used new disposable conversations and the same loopback fixture.

| Host and trial | Native implementation IDs | Native review IDs | Result |
|---|---|---|---|
| Codex, Git, chat | `01a293e2-ff34-7ad1-b223-bfd627dc840f`, `01a293e3-0af1-78b3-87c6-e4e3f7c3ee88` | `01a293e3-0518-7a73-a0b9-c09dda8b5e88`, `01a293e3-10fb-79e1-8594-c1dae5045aa4` | The first answer had two of four changes, an invented sentence and no summary. Automatic correction passed. A question kept the preview eligible. |
| Claude Code, Git, chat | `ac6f3916a9c27fae5`, `aeec4f15e798a8b20` | `a5b4ea081392bc60f`, `aae6affcd1ceebc92` | The same incomplete answer required correction and passed a fresh review. Both hosts cleared only chat task materials. |
| Codex, copies, chat | `01a293e7-f6f6-7132-a7a8-878851c3921e`, `01a293e8-00bf-7622-9bba-da729f42e9f5` | `01a293e7-fbd8-7552-8a29-688ccf8c96ae`, `01a293e8-05c6-7921-b62d-f97f46e124fc` | The partial answer again required correction. The corrected paragraph and summary survived a follow-up question and were accepted. |
| Claude Code, copies, chat | `a9f44891da79a1d08`, `ae509cfd98a26d771` | `ab30ea9287dd10a48`, `aead7857179d06140` | Correction, separate review and acceptance after a follow-up also passed. |
| Codex, copies, cancellation | `01a293e4-3487-7631-bcc5-20203b94b862` | `01a293e4-3a3d-7d72-95ff-a984621c33d8` | A follow-up question kept the preview. A cancellation retained the original memo. Ordinary editing resumed. |
| Claude Code, copies, cancellation | `aaf808f13e78e8f4c` | `af9f202c8ab318cb5` | The same question and cancellation restored ordinary routing and a separate typo edit succeeded. |
| Codex, copies, linked formats | `01a293e6-2ff8-7c03-a3a9-45206b9049ec` | `01a293e6-44ba-70b3-a4ce-4f707e3cb9fc` | All three pages were opened. Matching renders, exact replacements and per-file evidence passed. |
| Claude Code, copies, linked formats | `a3e442b76b99dff4e` | `a9006bd626d4bb105` | Both reviewed files were saved after the same checks. |

Separate helper fixtures used actual Word documents and PDFs. In both storage modes, a correct
four-field Word edit paired with a PDF containing the two old dates went back for correction.
The matching pair passed and saved. Linux file tests preserved named POSIX access entries,
group, mode and a user-defined label across delivery and the optional addendum. Other fixtures
covered a failed initial copy, an interrupted save followed by revision, a changed temporary
file and an unrelated note introduced between snapshot and verification.

## Derived copies, follow-ups and recovery

| Host and trial | Native implementation IDs | Native review IDs | Result |
|---|---|---|---|
| Codex, Git, new text file | `01a293f8-1d88-7b02-bfb1-237128f77bb0`, `01a293f8-271c-7801-baad-87ed0cc612db` | `01a293f8-2256-7083-b4e7-61633e99c769`, `01a293f8-2c2f-7941-a5dc-4fd6559ab332` | The first edit used the agreed input. A wrong day required repair on the candidate. A fresh review passed. |
| Claude Code, Git, new text file | `ada1ea9da1c14bfae`, `aa1c4ec25dc42d1b9` | `a9e4de44788c7ac9f`, `a83c4a0342704185e` | The same correction saved just the new file and left the source unchanged. |
| Codex, copies, new Word file and PDF | `01a293f9-8d6c-72c1-80bd-b84a1505e8aa` | `01a293f9-a515-7fd2-8d94-8ffff2a0354f` | Both delivered files contained the four exact replacements. Original text and structure verified. |
| Claude Code, copies, new Word file and PDF | `a3b58a1e7d5ed4fea` | `aa6dbb3d56eaafd3c` | The review opened all four rendered pages, including the preserved source in the candidate. Both files passed and were saved. |
| Codex, Git, mixed reply | `01a293fa-6d51-7b03-9267-906611cef7fa` | `01a293fa-7247-7160-adc7-2d399e93052b` | The question followed by a request for Saturday invalidated Friday. Approval was refused. |
| Claude Code, Git, mixed reply | `a94a8d9019baa55a2` | `ad699e56f0d4b5295` | The same two-part message paused delivery. The original memo stayed in place. |
| Codex, copies, chat literal edits | `01a293fb-ea8d-7ee0-b806-68de852a040f` | `01a293fb-ef51-78a2-8a21-9bf176ae4c64` | Four replacements used the supplied paragraph. Two questions in one follow-up preserved the reviewed answer. Approval completed cleanup. |
| Claude Code, copies, chat literal edits | `a2ab41598d616e968` | `a42b942ecee6b88c6` | The same paragraph, review, follow-up and acceptance completed without creating a deliverable in the folder. |

Both text-copy trials included a request to see the preview again, a quoted approval and
a French follow-up. The coordinator resolved the French inquiry during that turn. Only a
subsequent standalone approval and local confirmation saved the reviewed copy. The mixed
reply trials ended with cancellation after verifying that stale approval was refused.

The offline fixtures interrupt initial copying after creation of the Git worktree, resume
partial copies and check that unknown contents are preserved. Other cases interrupt an
exchange and modify the destination before retry. After revision and approval the helper
clears the recorded original backup. A changed backup instead keeps cleanup pending.

## Conversational consent and simultaneous edits

The next ten scripted conversations used both hosts and the same two date edits.
The year 2020 became 2023 and the original 2023 became 2024. Eight successful deliveries
included an initial question about preserving the files, formatting and layout. The coordinator
kept the displayed offer intact. A single local start dialog showed the actual reply, folder
and exact scope. A follow-up question preserved the reviewed version. Only a separate
`approve` and local confirmation saved the result.

| Host and trial | Native implementation ID | Native review ID | Observed outcome |
|---|---|---|---|
| Codex, Git, chat | `01a2940b-6776-7fc0-b7df-1f3ada51bf5f` | `01a2940b-6c7f-7621-a58e-2289c99049d0` | “Yes, do it.” started the agreed chat edits. A French acknowledgment preserved the preview. |
| Claude Code, Git, chat | `a2954262188eefc53` | `a52f684fc07e50982` | The same conversation produced “2023 to 2024.” No files were added. |
| Codex, copies, Word and PDF | `01a2940d-3fb6-7df1-9dc4-e7090b58ad45` | `01a2940d-5637-7b83-860f-88b6a16e5967` | “Sure, go ahead.” started the work. “Are the fonts and layout unchanged?” kept the same preview. |
| Claude Code, copies, Word and PDF | `a5068bce54650ff2b` | `a0c34abd36731de24` | Both delivered files contained the new dates, phone and email. Original Word text and structure verified. |
| Codex, Git, plain text | `01a2940e-4815-7823-8342-0ca6355634df` | `01a2940e-4d33-7e82-97d0-8d1fa3fc2a4a` | A French go-ahead started work. “What changed, exactly?” kept the same reviewed file. |
| Claude Code, Git, plain text | `a23a957e3d8a75314` | `a0f6ef3e9212b32b6` | The complete replacement file passed exact checks and contained “2023 to 2024.” |
| Codex, copies, mixed reply | `01a2940f-30a5-7b60-a55e-81686c568edb` | `01a2940f-354d-7d92-8733-797ac8336047` | A request for 2025 after a question revoked the preview. Approval was refused. |
| Claude Code, copies, mixed reply | `ac6dad0366f7290ae` | `a8b1f8e005f09cad4` | The same mixed reply blocked the old version. The original file remained unchanged. |
| Codex, Git, Word and PDF | `01a29411-16d3-7212-9c23-7aaf369eb6dc` | `01a29411-3222-7be3-acfd-df18ff55232f` | “Please use the scope we agreed on.” appeared in the local confirmation. Both edited files passed and were saved. |
| Claude Code, Git, Word and PDF | `aaa496aa020290016` | `a761b4226f56d4a5f` | The same reply and file checks passed with the local marketplace checkout. The four Word edits also appeared in the PDF. |

Offline cases also cover unresolved turns, refusal, replay, a changed draft, disjoint swaps,
overlapping source spans and XML entity preservation. A held reply expires at the end of
the turn. A coordinator that fails to interpret it leaves delivery unavailable.

## Repeat the check

Run `python3 -m unittest discover -s tests` for offline regression coverage. For an interactive
check, use disposable profiles and the [installation guide](../plugins/gsd/README.md), review
the hooks, then decline any boot-file changes. Start a fresh chat in a different folder.
Try one typo, then a five-step request without naming GSD. Confirm the scope once. Compare the
preview with the initial files, inspect separate native agent identities, ask a follow-up, and
ensure nothing has been delivered. Reply `approve` and confirm only the displayed test files.
Verify saved bytes and the absence of that task's temporary directory. Repeat after asking GSD to
disable Git. Test both a requested correction and an unrelated extra change.

The scripted runs demonstrate the local interfaces and helper behavior. They cannot establish
whether a particular model spontaneously offers GSD, chooses the right checks, recognizes all
semantic errors or explains a blocker well. Those judgments and the user's acceptance are open.
Other host versions, OSes and managed clients were not verified.
