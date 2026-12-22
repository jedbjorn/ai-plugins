# Where the work happens

Take the first that fits. If one fails, use the next and mention it.

| Situation | Workspace |
|---|---|
| The project is a Git repository | A worktree on a new branch |
| Named files outside a repository, or files Git ignores | Private copies from the helper |
| The helper or Python 3.9+ is unavailable | A plain copy of the files in a temporary folder |
| The answer belongs in chat | No files |

## Git repository

This needs only Git. The GitHub CLI is useful later if the user wants a pull request.

1. Check `git status`. A worktree starts from a commit, so it won't include uncommitted work. If the
   task depends on that work, ask whether to commit it first or work in the current checkout.
2. Follow the project's branch and worktree conventions if it has them. Otherwise, from the repository:

   ```sh
   git worktree add -b gsd/short-name ../repo-gsd-short-name HEAD
   ```

   The host's own worktree option works too. Find out which path and branch it created, because
   the reviewer needs them. Record the starting commit.
3. Give the worker the absolute path, branch and base commit. It gets the whole repository. Ignored
   files such as dependencies, `.env` and build output are not there. Say how to set up what it needs.
4. After the worker commits, give the reviewer the same path and base commit. Add a detached worktree
   for the reviewer if more work continues on the branch.
5. When the user accepts, merge the branch the way the project does it. For a pull request they asked
   for, push and use `gh pr create`. If `gh` is missing, push and give them the branch link.
6. Remove the worktree with `git worktree remove PATH` once the work is merged or pushed. If Git
   refuses because of leftover changes, look at them before deciding. Keep unmerged branches unless
   the user says to drop them.

## Named files

The helper copies the named files, prepares a clean before-and-after for the reviewer, and checks
that the originals haven't changed before saving. Resolve `../../../tools/work.py` from this file and run it
from the user's folder with Python 3.9 or later.

| Step | Command |
|---|---|
| Start, with a JSON request on standard input | `work.py begin` |
| Prepare the reviewer's copy | `work.py review TASK_ID` |
| Prepare another round with the findings | `work.py repair TASK_ID` |
| Save the accepted version and clean up | `work.py save TASK_ID CANDIDATE_ID` |

```json
{"spec":"Change Tuesday to Friday in memo.txt. Keep everything else.","inputs":["memo.txt"],"outputs":["memo.txt"]}
```

Use relative paths with forward slashes. List a file you are replacing in both inputs and outputs. Each
command returns the folder for the next worker, and `review` returns the candidate ID. `begin --copies`
skips Git for the temporary copies. The helper allows four corrections.

If saving stops because an original changed, keep the copies and reconcile the versions with the user.
