# Send data to the local hook

Resolve `../../../tools/gsd.py` from this reference to its installed absolute path. Use the host shell tool with exactly this quoted here-document, without any command before or after it. Use a single JSON object.

During an active task use only GSD requests, reading, user communication and the native role tools. After a context reset you can reread this skill and its references with Read or `/usr/bin/cat -- PATH`.

```sh
python3 -IB '/absolute/installed/path/tools/gsd.py' <<'GSD'
{"action":"status"}
GSD
```

The script only validates the request. The trusted hook supplies a **GSD host receipt** through additional context. If missing, stop and explain that the user needs to trust or enable plugin hooks. Never invoke the hook manually or access its private storage.

| Action | Data and effect |
|---|---|
| `setup` | Optional `"git":false` opts out, true opts back in. Omit to keep the current preference. |
| `standards` | Preview only. Follow setup guidance. |
| `propose` | Draft a new task. Show the returned question verbatim. |
| `pause` | Immediately invalidate the active result on a change, including a change mixed with a question. |
| `inquiry` | For a `held` question or neutral acknowledgment with no requested change, preserve the exact offer or preview before answering. |
| `start` | Only for a `held` unqualified yes to the displayed offer. Request trusted confirmation of the original reply and scope. No arguments. |
| `cancel` | For a `held` refusal or cancellation, discard the unstarted offer or retain private work separately and resume ordinary chat. |
| `revise` | Replace an unstarted offer or draft a new revision after a scope change or explicitly authorized attempt. Preserve confirmed prior revisions. If you already paused an unstarted offer, use `propose`. |
| `recover` | Retry a confirmed initial snapshot after interruption. For a failed launch with no live worker and a `launch_pending` receipt, discard the unused marker and use the fresh one. |
| `status` | Read phase, next assignment, evidence, preview or blocker. |
| `spec` | Show the agreed Markdown on request. |

A hold is bound to the observed host turn. Resolve it before your final reply. Use only the action name. Never supply the user's words or an approval flag in a request. Unresolved holds expire at turn end. If a reply combines a question or go-ahead with a change, invalidate the old version and confirm the revised scope.

Use the six agreement fields in the example. Also provide `replacements` for literal-only edits to text, chat paragraphs or Word files. Map each output path and check ID to its unique source value and new value. The helper matches every edit against the same starting text. Overlapping source ranges require clarification. It compares the frozen candidate with those exact edits, including preserved Word structure. Omit this field for work requiring broader changes.

Paths are relative to the open folder. Put sources to leave untouched in inputs only. List an existing destination as both input and output, even for uncommitted edits. Every output must be new or changed. The helper adds exact file permissions and literal replacements to the question. Preserve them when showing it.

```json
{"action":"propose","offer":"I can replace Tuesday with Friday, preserve the rest and have it checked independently. Shall I go ahead?","goal":"Change only the meeting day from Tuesday to Friday.","inputs":["memo.txt"],"outputs":["memo.txt"],"preserve":"Keep all other text, spacing and formatting unchanged.","checks":{"day":"Exactly the original Tuesday becomes Friday.","file":"memo.txt is the sole output.","other":"All other bytes match the source."},"replacements":{"memo.txt":{"day":["Tuesday","Friday"]}}}
```

For a new copy, map it to its original input in `sources`. For example, `"sources":{"final.docx":"Resume.docx","final.pdf":"final.docx"}` starts literal edits from the original and binds the PDF export to the new Word copy. Corresponding names are paired automatically. Each check applies to every deliverable by default. For distinct outputs, restrict a check only to the files it concerns with `"targets":{"heading":["title.txt"]}`. Never exclude a required copy.

For chat use `"outputs":[]`. Include the exact paragraph in `chat_source` and key literal edits under `answer.txt`. If a separate one-line summary is requested, supply its own check ID in `summary`. Keep these fields internal. Use only facts supplied by the user.

```json
{"action":"propose","offer":"I can update the day, keep every other word and have the paragraph and one-line summary checked. Shall I proceed?","goal":"Correct the day in chat and summarize.","inputs":[],"outputs":[],"chat_source":"Alex meets on Monday.","replacements":{"answer.txt":{"day":["Monday","Friday"]}},"summary":"line","preserve":"Keep the rest of the paragraph unchanged.","checks":{"day":"Use Friday.","rest":"All other words match.","line":"Give a one-line summary of the change."}}
```

Ask one clear question. A natural affirmative such as `yes` starts the displayed work only after local sender confirmation. A user change invalidates the preview and pauses work. Use `revise` to confirm that change. A cancellation retains earlier materials separately and restores normal routing. A direct `approve` after preview is a separate acceptance. A direct `retry` can resume an interrupted, already authorized delivery. No shell command can substitute for those replies.
