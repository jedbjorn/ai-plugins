---
name: where-are-we
description: Track a large project on a status page in the browser. Use when work has many parts or subagents, or the user asks where things stand.
---

# State: where are we?

The user sees one page with what needs them, what is in progress, not started, future scope and done. You
check items off. The tool keeps the times and works out the progress, the time left and the timeline.
Don't estimate or report those yourself.

## How to

The tool is [state.py](../../tools/state.py), two folders above this skill. Run it by its absolute path with
Python 3.9 or later: `python3`, or `py` on Windows. Run it in the project folder or add `--project DIR`.

| Command | What it does |
| --- | --- |
| `state.py example` | Prints a small file in the right format |
| `state.py new FILE` | Starts the list and opens the page in the browser |
| `state.py update --done 3 4 --doing 5` | Checks off and moves items by number |
| `state.py update --needs 6 "Which disk?"` | Says what you need from the user |
| `state.py update --add "Refunds" --group Checkout` | Adds an item. `--as later` for future scope |
| `state.py show` | Prints what is open |
| `state.py open` | Opens the page again |
| `state.py close` | Deletes the list |

1. **Start** when a job has many parts or subagents and has no list yet. Write the JSON file to a temporary folder.
   One item is one result the user would recognize, not a step or a file. If `opened` is false, give the user the `url`.
2. **On every push** the main agent gets a note with the open items. Check off what is finished, mark what has
   started, and carry on. One command, and no summary in the chat: a hook shows the user the `line`. Without that note, do it after each push yourself.
3. **Between pushes** update only when you need the user, when they have answered, or when the scope changes.

Done means finished and checked, not just written. Mark items as `doing` when work on them starts, because
that is how the time is measured. Subagents report to the main agent and leave the list alone.

If the user asks "State?", bring the list up to date, run `open` and answer in one or two sentences. If the page cannot start in
a sandbox, ask to run the same command outside it. Failing that, `open --copy` makes a snapshot.
