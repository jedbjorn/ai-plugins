# Installation reference for agents

Use this reference when someone asks you to install a plugin from
[jedbjorn/ai-plugins](https://github.com/jedbjorn/ai-plugins). Run the relevant steps
in the authorized local environment. The [user guide](install.md) has the copyable requests.

## Identify the target

1. Confirm which local agent and operating system you are working with. Check the
   [support matrix](../README.md#find-your-plugin). Install only the requested package.
   Never substitute a Windows or Arch build for another platform.
2. Check the host's available plugin commands and list installed plugins and marketplaces.
   Reuse a matching source. If the marketplace name belongs to an unrelated repository, stop
   and report the collision. Preserve existing settings, profiles, brand files and work.
3. Review the selected package's README, manifest and any hooks. Show the user the trust
   decision for GSD **before** enabling it. Check the requested scope. The commands below
   use the current user's CLI profile. Obtain any host-required permissions normally.
   If a managed policy prevents an action, report which step remains.
4. Keep installation separate from the user's working folder. The marketplace can fetch
   the public repo directly. A local checkout must stay available if registered as a source.

## Claude Code

[Plugin management](https://code.claude.com/docs/en/plugins/install) · [Manifest](../.claude-plugin/marketplace.json)

```sh
claude plugin marketplace list
claude plugin list --json
```

Register the marketplace once if absent.

```sh
claude plugin marketplace add jedbjorn/ai-plugins
```

Choose **one** row. The same CLI syntax works on Windows.

| Target | Installation |
| --- | --- |
| [Video on Arch Linux](../plugins/arch-linux/video-pipeline/README.md) | `claude plugin install video-pipeline@ai-plugins` |
| [Video on Windows](../plugins/windows/video-pipeline-windows/README.md) | `claude plugin install video-pipeline-windows@ai-plugins` |
| [Presentations on Arch Linux](../plugins/arch-linux/presentation-pipeline/README.md) | `claude plugin install presentation-pipeline@ai-plugins` |
| [Presentations on Windows](../plugins/windows/presentation-pipeline-windows/README.md) | `claude plugin install presentation-pipeline-windows@ai-plugins` |
| [GSD on Linux](../plugins/gsd/README.md) | `claude plugin install gsd@ai-plugins` |

Verify the package ID, version and enabled state with `claude plugin list --json`.
For a stale GitHub catalog, `claude plugin marketplace update ai-plugins` refreshes its index.
Use the normal plugin update process if an installed copy needs updating.
Do not install both operating-system editions of a media plugin together.

## Codex CLI

[Plugin commands](https://learn.chatgpt.com/docs/developer-commands?surface=cli) · [Manifest](../.agents/plugins/marketplace.json)

```sh
codex plugin marketplace list --json
codex plugin list --json
```

This catalog's name is **video-tools**, including for GSD. Add it only if absent.

```sh
codex plugin marketplace add jedbjorn/ai-plugins --json
```

| Target | Installation |
| --- | --- |
| [Video on Arch Linux](../plugins/arch-linux/video-pipeline/README.md) | `codex plugin add video-pipeline@video-tools --json` |
| [GSD on Linux](../plugins/gsd/README.md) | `codex plugin add gsd@video-tools --json` |

Record `installedPath` from the install result. Check the enabled package and version with
`codex plugin list --marketplace video-tools --json`. A stale Git catalog can be refreshed
with `codex plugin marketplace upgrade video-tools`. Check the installed version separately.
Do not remove an existing installation or its data to resolve a conflict without permission.

### GSD in Codex

Review [host requirements](../plugins/gsd/README.md#codex) with the user. For workspace editing,
show them the exact bundled [reader profile](../plugins/gsd/native/gsd-reader.toml). With permission,
copy it from the verified installed path to their personal agents folder. Set `plugin` to the
absolute `installedPath` returned above. If the target exists, compare it and report any conflict.
Keep config.toml and unrelated files untouched.

```sh
agents="${CODEX_HOME:-$HOME/.codex}/agents"
mkdir -p "$agents"
cp --no-clobber "$plugin/native/gsd-reader.toml" "$agents/"
cmp "$plugin/native/gsd-reader.toml" "$agents/gsd-reader.toml"
```

The native profile restricts the workers. The tested session uses a restricted network and
`--sandbox workspace-write --ask-for-approval never`. In this mode the agent cannot escalate.
Explain the limits before a new session. Keep them session-specific. Do not silently change a
user's global policies, grant hook trust on their behalf or launch a nested agent. If the current
client cannot supply the needed session, explain what the user must select in their host.

## Finish in the user's folder

- If the CLI requires a new chat for [plugin discovery](https://learn.chatgpt.com/docs/plugins),
  give one short handoff with the verified installation and next request. Let the user open
  the new session. A successful install is only the first check.
- For video, invoke the installed [setup skill](../plugins/arch-linux/video-pipeline/skills/setup/SKILL.md)
  or [Windows setup](../plugins/windows/video-pipeline-windows/skills/setup/SKILL.md) in the channel
  workspace. Respect the user's choices on extra software, the speech model and external services.
- For decks, use [setup](../plugins/arch-linux/presentation-pipeline/skills/setup/SKILL.md)
  or [Windows setup](../plugins/windows/presentation-pipeline-windows/skills/setup/SKILL.md).
  Confirm the actual browser works and show the specimen.
- For GSD on either host, use [coordinator setup](../plugins/gsd/skills/coordinator/references/setup.md)
  after the user trusts the reviewed hooks. Verify local confirmation and native delegation.
  Let the user personally confirm the trial and acceptance. Keep the optional instruction-file
  addendum separate.
- Summarize the installed version, successful checks, any pending trust or restart, and what's
  ready to try. Keep user-facing steps in plain language.
