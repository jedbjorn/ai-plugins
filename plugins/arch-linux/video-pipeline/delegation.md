# Who does the work: models and agents

Use these handoff rules only when delegation is enabled and authorized. Follow [runtime notes](runtime.md) for a single-session host.

A video has two kinds of work in it. A few decisions shape the whole thing: what stays, in what order, what the
cards, the thumbnails and the upload text say. They take few tokens and are expensive to get wrong. Nearly
everything else is running the tools and reading what they print until a check passes. That takes many tokens
and a tool proves the result. Send each kind to the model that fits it, and keep the conversation with the
owner short enough to stay sharp for a whole video.

Each skill has a "Who does what" table that sorts its steps. This file holds the rules that are the same for
all of them. Read it before the first hand-over of a session.

## The tiers

The owner's profile names them (`working.agents` in `channel.json`; the `agents` row of `channel.py show`):

| Tier | Work | Starter models |
|---|---|---|
| `design` | What is kept, cut and reordered; the outline; every word a viewer reads; any weighing of one thing against another | Fable, Astra, then Opus, then Sol |
| `bulk` | Running the tools until the checks pass: intake, the redaction scans, the verify loop, renders, crops, frame sheets | Sonnet, Sol |

Each list holds model families in the owner's order of preference, across providers. Use the first one
available to this session. A later entry is used when no earlier one is available. An owner who wants to
spend less moves a cheaper model up. The lists are the owner's; do not swap in a model that is not on one
because it seems close.

Start every agent, design or bulk, at the thinking level the profile gives (`effort`; high is the package's
recommendation and the starter value).

## Which one are you

Any model on either list can run the main chat. Find the first model on the `design` list that is available
to this session, as an agent or as you.

- **That first model is you.** Do the design work yourself, in the conversation: handing it to an equal costs
  a briefing and gains nothing. Hand the bulk jobs to `bulk` agents.
- **It is another model**, whether you are lower on the list or not on it. Hand the design work to an agent
  of that model and take its decisions as made; do not redo or adjust them yourself. Bulk jobs go to `bulk`
  agents; if you are on the `bulk` list, do the short ones yourself.
- **No listed agent is available for a tier.** Do that work and its checks in the current session.
- **`delegate` is false or handoffs are unavailable or unauthorized.** Do every step in this session.

Hand work over as each skill's table says. Do not do a bulk agent's job in the conversation because it looks
quick, and do not make a design decision yourself because the answer looks obvious.

In the review, say in one line which model did the design work and which did the rest.

## What is worth handing over

A job earns an agent when it reads much and concludes little: a scan of a recording, a verify loop, a sheet
of frames to look at. An agent starts knowing nothing and reads the skill and the profile again, so it does
not pay for:

- a handful of commands (making folders, `ffprobe`, copying a file, the whole `headshot` skill);
- anything that needs the owner's answer part-way (`setup`, a pick, a redline conversation);
- a job whose brief would be longer than the job.

## The brief

Give paths, never contents. The edit is already data in `edit/` and the project's state is in its `README.md`,
so a brief is short:

1. The goal in one sentence, and where the job stops.
2. The folder to run in, and the file with the steps to follow, by full path: the step's own file where the
   skill has one (`cut.md`, `build.md`, `thumbnails.md`, `short.md`), else the `SKILL.md` and the step numbers. Do not
   retype the steps.
3. What it reads and what it writes, as file names.
4. What it must not decide (the list below).
5. What to send back (the next section).

Never paste a transcript, a text dump, the profile or tool output into a brief.

## What comes back

The work comes back as files in `edit/`, `work/` and the published folders. The message is ten lines or fewer:

- what was made, as paths;
- each check with its numbers ("verify: nothing flagged, 3 cuts pinned", "scan of the cut: 0 stretches,
  control phrase in 412 samples");
- what needs a decision, with a time and a still's path where there is one;
- what it could not do, and what it tried.

No transcript, no tool output, no frames. A design agent's message also carries the words it chose that are
not in a file yet (card lines, headlines), since the next brief needs them.

## What a bulk agent does not decide

It stops and reports instead of choosing:

- what is kept, cut or moved, and any wording a viewer reads;
- an `ask` match, or a personal detail on neither list (it blurs it in the working copy and reports it, as
  the `redact` skill says);
- whether something said on camera is wrong;
- any pick that is the owner's (headshot, thumbnail, title);
- deleting anything: `tidy.py --apply` and the deletion of options that lost are run by the session that
  talks to the owner;
- a check that still fails after three tries. It reports the cut, what it tried and what `inspect` showed.

This list goes into every bulk brief by reference to this file.

## Checking what comes back

Trust the proof, not the report, and do not do the job twice.

- Every bulk job here ends in a check that a tool makes (`verify_cut.py`, `screen_text.py find` with a
  control, the frame sheet). The numbers in the message are the result.
- Where a miss cannot be undone, run the last check again yourself: the privacy search on any file about to be
  shown to the owner or published. It is one command on a dump that already exists.
- Look at one sheet of frames from a finished cut yourself before it goes to the owner.
- Do not read an agent's working files, and do not start a reviewing agent for a job a tool has proved.
- Words have no tool. Read what a design agent wrote for a viewer (it is short) against the profile's voice
  before the owner sees it; send it back with the line that is off rather than rewriting it yourself.

## Running the tools

- **Run each command as the skill gives it, directly.** Do not wrap a round in a script of your own. A wrapper
  that fails on its first line renders nothing and says nothing.
- **Quote every path.** Workspaces have spaces in their names; an unquoted `$P` or folder splits in two and
  the command dies before the tool starts.
- **Never wait on a marker file.** A command run in the background reports when it ends: wait for that. If
  you are waiting and nothing has been written for two minutes, check that the process is still alive before
  waiting longer, and report a dead one at once.
- **A failure is a result.** Read the last lines of the error or of `work/check.log`, fix the command, run it
  again; after three tries, send back what you tried.

## Several at once

Jobs that share no files run together: redaction (the picture) beside the paper edit (the transcript); at
publish, the thumbnails, the upload text and the Short. Two agents never write the same file. The project
`README.md` is written by the main session from their messages.

## Tokens, with or without agents

- **Let the tools do the rounds.** `cutlist.py check` is the whole verify round in one call; `screen_text.py
  audit` is the whole search for personal details, with its control and its dense re-reads. Both answer in a
  few lines and keep the rest in a file in `work/`. Run the single steps by hand only to look closer at
  something they flagged.
- **One full read of the transcript**, by the design tier. After that, work from the cut list:
  `cutlist.py list work/resolved.json` (add `--text` for everything said). Do not open `resolved.json`, a
  transcript's JSON or a text dump as a file.
- **Pictures from `frames.py`**, which makes them at a size that is cheap to read: `sheet` for one page of
  frames with their times, `still --grid` to take coordinates, `boxes` for each blur cropped to itself at
  full sharpness. Do not open whole frames to check one small thing.
- **Tool output goes to a file** in `work/` when it is long (`ffmpeg -hide_banner -loglevel error`); read the
  lines that matter.
- **The profile once a session**, in the short form. `--json` only for a setting the short form does not show.
- **Each reader its own file.** A skill's `SKILL.md` holds the decisions and the order of work; the mechanics
  of a step that is handed over are in a file beside it (`cut.md`, `build.md`, `thumbnails.md`, `short.md`). A brief names
  that file, and the agent reads it instead of the whole skill.
- **Renders run in the background** and report when they finish; do not poll them.
- **Redlines change the paper edit.** Edit the keeps and run again from the check; do not plan the video
  again from the transcript. A redline that changes what the video is about goes back to the design tier.
