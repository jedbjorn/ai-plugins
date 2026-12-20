# GSD host and recovery reference

[Install with your agent](README.md) · [Coordinator setup](skills/coordinator/references/setup.md)

## Standard workflow

The default plugin uses native agents and a [static reminder](hooks/hooks.json) that prints a
routing hint. Explicit GSD requests work without that reminder. The coordinator keeps the
agreed text in chat and treats only the user's direct approval as acceptance. Worker instructions
and the host's normal permissions govern access. There is no system-level lock on the brief.

For files, [the workspace helper](tools/work.py) creates a disposable repository containing only
the agreed input copies. Each role gets its own detached worktree and a separate copy of the
brief. Without Git, it uses separate directories. The project path and the coordinator's
agreement stay out of Git. Workers may still inherit host instructions or have permission to
read other paths. Use a trusted local session.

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

## Protected Linux workflow

For existing users who need verified hooks, a local confirmation dialog and read-only workers,
the [optional builder](https://github.com/jedbjorn/ai-plugins/blob/main/scripts/prepare_guarded.py) creates a separate local marketplace
from the [guarded definitions](https://github.com/jedbjorn/ai-plugins/tree/main/plugins/gsd/guarded). Ask your agent to use the protected installation steps
in the [agent guide](https://github.com/jedbjorn/ai-plugins/blob/main/docs/agent-install.md#optional-protected-gsd-on-linux). Use a separate
profile for this variant. Never run both coordinators in one conversation.

The following sections apply only to that workflow.

### Separate Codex homes

GSD uses the current session’s `CODEX_HOME`, falling back to `~/.codex` when unset or empty.
Keep the bundled reader in that home’s `agents` folder. You can leave the other installation’s
reader and MCP servers in place. A conflict names the file that needs attention.

The protected Linux CLI check covers the local system, user, selected profile and trusted
project layers. It follows [Codex project discovery](https://learn.chatgpt.com/docs/config-file/config-advanced).
It checks nested agent definitions even in folders with no config file. A second active
`gsd-reader`, an unverifiable profile or a server with unverified write access stops handoff.
Command-line overrides affecting those decisions require a separate session. The hook cannot
audit remote or enterprise policies. Use this check only with the supported local configuration.

### Protected boundaries and recovery

- The main chat judges complexity. The [routing table](https://github.com/jedbjorn/ai-plugins/blob/main/plugins/gsd/guarded/skills/coordinator/references/routing.md)
  and a short [prompt hook](https://learn.chatgpt.com/docs/hooks?surface=cli) guide it without a
  separate model request. The rule cannot guarantee any particular model's judgment. If automatic
  reminders are unavailable, explicitly ask for GSD to discuss scope. Protected delegation and
  acceptance require working hooks.
- GSD supports chat text and named ordinary files in existing directories under the current folder.
  Include each existing destination among the inputs. Hidden Git metadata, symlinks, hardlinks,
  privileged files and boot-file writes through a task are refused. Preserve backups independently.
- Workers receive the agreed Markdown, authorized files and checks as data. They can return complete
  files or unique literal replacements. New copies start from the agreed source. Repairs use
  the last reviewed candidate. A helper stages the edits. It never runs worker-supplied code.
  The helper checks declared literal replacements against the original, including exact chat edits.
  It checks each observation in all applicable outputs, compares linked Word and PDF page renders
  and verifies a requested one-line summary separately. Meaning and other appearance checks rely
  on the independent reviewer. Every listed output must be new or changed.
  Code that needs execution, a missing viewer or other unavailable evidence must be reported as
  unverified. For Word replacements within a single text run and isolated PDF export or visual checks,
  install Bubblewrap, LibreOffice and Poppler with the needed fonts. These tools are optional for
  ordinary text tasks. Complex Word fields, macros and split runs may need a different tool.
- Git snapshots use a separate private repository. Copy mode uses no Git. The helper also checks a
  byte and permission inventory. A mismatch or changed destination pauses the affected operation.
  Reply `retry` after a temporary failure during the initial snapshot. If Git was interrupted between
  recorded stages, GSD may be unable to verify the new metadata. It keeps those files and stops.
  In that case, cancel the pending task and agree a fresh one. Cancellation keeps the old copies.
  After an interrupted save or cleanup, reply `retry` to finish the accepted delivery. If a destination changed, reconcile
  the newer version before agreeing a revision. The helper verifies original permissions, group,
  access-control entries and extended attributes before exchange. If it cannot preserve them,
  the original stays in place. Unexpected temporary data is retained and reported.
- Cancellation keeps private work separately and returns the conversation to normal. An unrelated
  task's approval cannot remove the canceled work. Missing confirmation or an exhausted review
  budget leaves pending copies intact. The [Claude hook interface](https://code.claude.com/docs/en/hooks)
  can also see background events. Never treat a notification as a user's acceptance. Task cleanup
  leaves the optional communication text, installation preferences and replay-prevention identifiers
  in place. Chat history, model-provider retention and backups are controlled by the host.
- The trust boundary is the locally reviewed plugin, its installed host and the operating system.
  Other people or programs with unrestricted access to the same account can change that environment.
  Use only trusted integrations. This build requires Linux local file handles, atomic exchanges and
  host process verification. Native Windows, macOS and remote or managed clients are unverified.

## Validation

From the repository root, run `python3 -m unittest discover -s tests`. The offline fixtures use
temporary projects and fake host events. See `tests/gsd-host-checks.md` in the repository
for CLI versions, native handoffs, the limits of scripted testing and the remaining hands-on check.

[Apache 2.0](LICENSE)
