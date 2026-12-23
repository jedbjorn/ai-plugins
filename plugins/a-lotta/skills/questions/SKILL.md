---
name: questions
description: Ask the user many questions on a browser page while the chat continues. Use when a project has a lot of open questions.
---

# A lot of questions

Use this by yourself once five or more questions are open. Ask fewer in the chat.

## How to

The tool is [page.py](../../tools/page.py), two folders above this skill. Run it by its absolute path with
Python 3.9 or later: `python3`, or `py` on Windows.

| Command | What it does |
| --- | --- |
| `page.py example` | Prints a small file in the right format |
| `page.py open FILE` | Opens the questions in the browser, ten per batch, and prints the page `id` |
| `page.py open FILE --to ID` | Adds questions with new ids to that page |
| `page.py answers ID` | Prints what the user sent since the last time |
| `page.py answers ID --wait` | The same, but returns only when something was sent |
| `page.py withdraw ID QUESTION...` | Takes questions off the page |
| `page.py list` | Finds open pages |
| `page.py close ID` | Stops the page and deletes its questions and answers |

1. **Collect.** Leave out what the files or the chat already settle. Put urgent questions first. Each one
   needs a plain question, a short `about`, real `options` with their cost in `why`, and a `recommended`
   one if you have a view. Don't pad a batch, and never ask for passwords or keys.
2. **Open.** Write the JSON file to a temporary folder and open it. If `opened` is false, give the user the `url`.
   Otherwise say nothing about it. A hook shows the user the `line` with the link.
3. **Keep going.** Do whatever doesn't depend on them.
4. **Pick up answers.** If your host wakes you when a background command ends (Claude Code:
   `run_in_background`), run `answers ID --wait` that way, and again while questions are open. Otherwise run `answers ID`
   at the start of each turn. Never block the chat by waiting.
5. **Finish.** Write lasting decisions where the project keeps them, then `close`.

## Reading the answers

Answers on the page count like answers in the chat. They come in parts.

- A `comment` outranks the `choice` beside it. No choice and a comment is the user's own answer.
- `dismissed` is not a yes. Go without it, or take the careful default and say so.
- `open` has no answer yet. Don't guess.
- Answered in the chat instead? `withdraw` the question.

If the page cannot start in a sandbox, ask to run the same command outside it. Failing that,
`open FILE --copy` makes a page whose answers the user pastes into the chat.
