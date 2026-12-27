# Choose by deliverable

Answers and read-only work need no worktree, commit or save. Give workers the relevant sources.
For file changes use absolute paths and preserve the user's existing work.

## Repository changes

Follow the user's and project's workflow. Default to an isolated branch for edits.

1. Check `git status`. Worktrees exclude uncommitted and ignored files. If the task depends on
   those, use an authorized checkout or copy. Ask only if a real choice remains.
2. Use the host's worktree option or `git worktree add -b gsd/short-name ../repo-gsd-short-name HEAD`.
   Give the worker its path, branch, starting commit and setup needs. Use separate worktrees for
   parallel edits. Assign commits only when needed for delivery.
3. Review the diff from the starting point. Keep the reviewed commit or snapshot as the next
   patch base. Include new files. Review a stable copy if edits continue.
4. If the merge target moved, reconcile overlapping changes and recheck only affected behavior.
   Preview again if the agreed result changes. Merge the accepted version following project conventions.
   Push or create a PR only on request.
   Remove temporary worktrees after merge or requested push. Preserve pending work and inspect
   leftovers before cleanup.

## Named files outside Git or ignored by it

Run [work.py](../../../tools/work.py) by absolute path from the user's folder with Python 3.9+.
Pass the brief and relative paths on standard input to `begin`. List replacements in both arrays.

```json
{"spec":"Change Tuesday to Friday. Preserve everything else.","inputs":["memo.txt"],"outputs":["memo.txt"]}
```

- `begin` returns the worker folder. Use `begin --copies` without Git.
- `review TASK_ID` returns the review folder and candidate ID.
- For corrections run `repair TASK_ID`, then `review TASK_ID` after the fix. Compare successive
  review folders' `files/` directories. The helper allows four corrections.
- `save TASK_ID CANDIDATE_ID` saves the accepted version and cleans up.

If the helper is unavailable, use private copies. Preserve both versions if an original changes.
Never overwrite intervening work.
