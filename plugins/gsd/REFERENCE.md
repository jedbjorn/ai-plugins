# GSD host and recovery reference

[Install with your agent](README.md) · [Coordinator setup](skills/coordinator/references/setup.md)

## Standard workflow

The default plugin uses native agents and a [static reminder](hooks/hooks.json) that prints a
routing hint. Explicit GSD requests work without that reminder. The coordinator keeps the
brief in chat. It delivers answers directly and waits for acceptance before merging or saving files.
Workers have their normal tools
under the host's usual permissions. GSD gives them instructions and adds no restrictions of its own.

For repository edits, each implementation worker normally gets a worktree on its own branch,
created with ordinary Git commands. It includes committed files only. Uncommitted changes and
ignored files stay in your checkout. The reviewer checks the branch against its starting commit.
[Workspaces](skills/coordinator/references/workspaces.md) lists the steps and fallbacks.

For named files outside a repository, [the workspace helper](tools/work.py) creates a disposable repository containing only
the agreed input copies. Each role gets its own detached worktree and a separate copy of the
brief. Without Git, it uses separate directories. The project path and the coordinator's
agreement stay out of Git. Workers may still inherit host instructions or have permission to
read other paths. Use a trusted local session.

These notes apply to the helper.

- Existing destinations must also be inputs. Use ordinary files in existing directories below the
  open folder. Links, reparse points, Git metadata and special files are refused.
- The reviewer receives clean inputs and a copy of the proposed outputs. The helper compares
  content hashes at delivery. The agent checks meaning, format and scope. No helper can establish
  that an agent actually reviewed the work.
- Saving checks all original versions first. New files use exclusive creation. Existing files are
  written in place to preserve access permissions. A save is not an atomic transaction across
  files. An interruption can leave a partial file. GSD retains the input copies on a failed write.
  Compare them with the current files before recovery. A changed destination needs reconciliation.
  Keep separate backups of important work.
- Only a successful verified save removes the temporary task folder. If a conversation ends
  earlier, treat leftover copies as private. Temporary storage can be cleared by the OS.

## Keep your connected tools

GSD runs in your usual local app. The installer uses the existing plugin manager and checks
disposable files. It does not configure a reader account, change the network or sandbox,
adjust approvals or disable MCP servers. The only automatic hook prints a reminder.
If the host does not run hooks, ask for GSD by name.

### Upgrading from 0.1

Use the [same install request](README.md#copy-and-paste-into-your-agent) in your usual app.
An open Codex chat can keep calling a hook from the older version. The installer preserves
those existing 0.1 files during an upgrade so the chat can finish. A fresh chat loads the
new version. Repeating the request checks an enabled, current install in place.

If you still have a pending 0.1 task, keep its original session and copies until you have
recovered the work. A new version cannot accept an old preview. Inspect the candidate
and original independently before starting a new task.

An older setup might have opened Codex with a separate home and restrictive launch options.
That session may have a different list of plugins and servers. Settings supplied at launch
stay with the running process. No profile migration is necessary.

If a tool seems missing, ask your agent to check its visibility in your usual session and
use the integration’s own connection check. A missing tool in one chat does not mean
you lost its saved connection. Leave credentials, old conversations, MCP registrations,
permission settings and project files in place.

[Native checks](https://github.com/jedbjorn/ai-plugins/blob/main/tests/platform-checks.md) ·
[Report a problem](https://github.com/jedbjorn/ai-plugins/issues)
