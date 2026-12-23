# State

Where are we at with this ridiculous thing I asked you to do in one chat with all those subagents? One page tells you.

[Read a sample status](https://jedbjorn.github.io/ai-plugins/#state) · [Copy the install request](https://jedbjorn.github.io/ai-plugins/#install-state)

## How it works

1. Your agent starts a list when a job has many parts or subagents. You can also just ask **State?**
2. The page opens in your browser: **Needs you**, **In progress**, **Not started**, **Future scope** and **Done**.
   Use the chips to see only one of them.
3. When your main agent pushes, a hook shows it the open items. It checks off what is finished and carries on.
   You don't have to ask or remind it.
4. An open page updates by itself within a few seconds. A line in the chat says what was finished, how much is done and
   where the page is. A hook adds it, not your agent.

The page follows your system's light or dark mode. The round button at the top switches it, and later pages
remember your choice.

## Where the numbers come from

The agent only checks things off. The tool notes the time and does the rest.

- **Progress** is the share of finished items. Future scope doesn't count.
- **Time left** appears after three items were finished at different times. It compares the pace of the last ten items with the pace
  since the start, and gives you both ends. If nothing gets finished, the estimate grows.
- **Timeline** shows when work on each group ran. The dashed part is the estimate, one group after the other.
- Items that were done before tracking started count as progress, but not for the pace.

It is an estimate. Every item counts the same, nights and pauses are included, and nobody knows how long you take to answer.

## Good to know

- There is one list per project, also across Git worktrees. It is kept in your user profile, not in the repository.
- Only a push by the main agent through its shell triggers the update. A push by a subagent or from your own terminal does not.
- If a project has no list, the agent gets a short hint at its first push in a chat.
- In Codex and ChatGPT desktop you may have to trust the plugin's hook first. Without the hook the agent is told to update after a push by itself.
- After three days without a visit the page stops. It comes back with the next update.

[What stays on your computer](install.md#privacy) · [Plugin](../plugins/state) · [All guides](README.md)
