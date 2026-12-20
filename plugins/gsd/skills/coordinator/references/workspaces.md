# File tasks

Resolve `../../../tools/work.py` from this file. Use the same Python 3.9+ interpreter, working
directory and temporary folder throughout. On Windows prefer the installed Python or launcher.
Use normal argument arrays and UTF-8. These are internal agent operations. Run them yourself.

1. After scope agreement, call the helper with `begin` and send one JSON object on standard input.
   A temporary UTF-8 JSON file passed as the next argument works too. Remove that request file once
   consumed. Supply the agreed text with exact paths, constraints and acceptance checks. Use relative
   paths with forward slashes and existing parent directories. Include every existing destination in
   inputs and outputs. List only the named files. Add `--copies` when the user opts out of Git.
   If Git cannot start, the helper automatically selects plain copies. Use the reported storage mode.

   ```json
   {"spec":"Change Tuesday to Friday in memo.txt. Preserve all other bytes. Verify the one-word diff.","inputs":["memo.txt"],"outputs":["memo.txt"]}
   ```

2. Keep the task ID in the main chat. Send only the returned `folder` to the implementation worker,
   with its role instructions. It contains `spec.md` and `files/`. All edits go in that copy.
3. When the worker finishes, call `review TASK_ID`. Keep the returned candidate ID. Give the fresh
   reviewer only its new folder with `spec.md`, `files/`, `comparison.json` and the input copies under
   `before/` if inputs exist. The helper records byte counts and hashes and includes escaped text
   for UTF-8 outputs of up to 1,024 bytes. These facts let the reviewer inspect exact line endings
   even in a read-only viewer. Wait for the independent verdict.
4. For a failed review call `repair TASK_ID`, give the returned folder and concrete findings to
   a fresh implementation worker, then repeat step 3. A repair after review includes the last
   candidate. If the first worker stopped or produced incomplete files and review could not start,
   the same call gives a clean copy of the inputs. Stop after four corrections. Report any rejected
   paths or missing checks. Never edit the original as a workaround.
5. For a pass, preview only the named outputs in the review folder's `files/` directory.
   Show their exact destinations. After the user's direct `approve` for that specific preview,
   run `save TASK_ID CANDIDATE_ID`. This writes only the named outputs, verifies their contents and
   removes that task's temporary files. Report the saved paths and cleanup. If saving stops,
   preserve the copies, report any files already written and reconcile changed originals first.

The coordinator is responsible for consent. Worktrees separate files and history. They do not
restrict what software with access to the same account can read. The user's project stays out of
the temporary Git repository except for the agreed input copies. Do not send sensitive paths or
unrelated project context to workers.
