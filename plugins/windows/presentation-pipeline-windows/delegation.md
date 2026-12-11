# Who does the work: models and agents

A deck has two kinds of work in it. A few decisions shape the whole thing: what the talk is for, the order of
the story, every word the audience reads, what the brand looks like. They take few tokens and are expensive to
get wrong. Nearly everything else is running the tools and reading what they print until a check passes: reading
brand sources, building, fixing a slide that does not fit, recording, packaging. That takes many tokens and a
tool proves the result. Send each kind to the model that fits it, and keep the conversation with the owner
short enough to stay sharp for a whole deck.

Each skill has a "Who does what" table that sorts its steps. This file holds the rules that are the same for
all of them. Read it before the first hand-over of a session.

## The tiers

The owner's profile names them (`working.agents` in `presentations.json`; the `agents` row of `deck.py show`):

| Tier | Work | Starter models |
|---|---|---|
| `design` | The brief, the story and its order, the outline, every word on a slide and in the notes, the look of the brand, what a diagram must show, the video's edit | Fable, then Opus |
| `bulk` | Running the tools until the checks pass: reading brand sources, builds, layout fixes, drawing a diagram from its description, posters, recording, packaging | Sonnet |

Each list holds model families in the owner's order of preference. Use the first one available to this
session; a later entry is used when no earlier one is. An owner who wants to spend less moves a cheaper model
up. The lists are the owner's: do not swap in a model that is not on one because it seems close.

Start every agent at the thinking level the profile gives (`effort`; high is the starter value).

## The package's agents

Two agents come with the package, so that a brief does not have to repeat the standing rules:

| Agent | For | Default model |
|---|---|---|
| `presentation-pipeline-windows:builder` | Any bulk job on a deck: build, check, fix, draw, record, package | Sonnet |
| `presentation-pipeline-windows:reader` | Reading brand sources with `ingest.py` and reporting what is in them | Haiku |

Start them by those names when the session lists them, and pass the model from the owner's `bulk` list when it
differs from the default. Where they are not listed (the skills were linked in without the plugin), start a
general agent with the same brief and add one line: "Read `delegation.md` in the package first."

## Which one are you

Any model on either list can run the main chat. Find the first model on the `design` list that is available
to this session, as an agent or as you.

- **That first model is you.** Do the design work yourself, in the conversation: handing it to an equal costs
  a briefing and gains nothing. Hand the bulk jobs to agents.
- **It is another model**, whether you are lower on the list or not on it. Hand the design work to an agent
  of that model and take its decisions as made; do not redo or adjust them yourself. Bulk jobs go to `bulk`
  agents; if you are on the `bulk` list, do the short ones yourself.
- **None of them is available.** Tell the owner before the first design step which model would do it, and let
  them choose between switching the session and going ahead.
- **`delegate` is false**: no agents; you do every step. The same question applies if you are not on the
  `design` list.

Hand work over as each skill's table says. Do not do a bulk agent's job in the conversation because it looks
quick, and do not make a design decision yourself because the answer looks obvious.

In the review, say in one line which model did the design work and which did the rest.

## What is worth handing over

A job earns an agent when it reads much and concludes little: several brand sources, a build-and-check loop on
a twenty-slide deck, a recording. An agent starts knowing nothing and reads the skill and the profile again, so
it does not pay for:

- a handful of commands (making a deck folder, one rebuild after a one-word redline, `deck.py pdf`);
- anything that needs the owner's answer part-way (the interview, the brand choices, an outline review);
- a job whose brief would be longer than the job.

## The brief

Give paths, never contents. The deck is already data in `deck.json`, and its state is in its `README.md`, so a
brief is short:

1. The goal in one sentence, and where the job stops.
2. The deck folder, and the file with the steps to follow, by full path: the step's own file where the skill
   has one (`sources.md`, `checks.md`, `diagrams.md`, `video.md`), else the `SKILL.md` and the step numbers.
   Do not retype the steps.
3. What it reads and what it writes, as file names.
4. What it must not decide (the list below), by reference to this file.
5. What to send back (the next section).

Never paste an outline, a source document, the profile or tool output into a brief.

## What comes back

The work comes back as files: `deck.json`, `assets/`, `dist/`, `review/`, `export/`, `brand/sources/`. The
message is ten lines or fewer:

- what was made, as paths;
- each check with its numbers ("layout: 14 states at 3 sizes, 0 problems", "runtime: 28 passed",
  "offline: 8 of 8 clips played");
- what it changed in `deck.json` to make something fit, field by field, and anything it could not make fit;
- what needs a decision, with the slide and the sheet's path;
- what it could not do, and what it tried.

No source text, no tool output, no pictures. A design agent's message also carries the words it chose that are
not in a file yet.

## What a bulk agent does not decide

It stops and reports instead of choosing:

- what the deck says: any heading, sentence, label or note. When text does not fit, it may shorten nothing
  itself; it reports the slide, the field and by how much it runs over, and may offer one wording;
- the order of slides, what is cut, which layout carries an idea;
- a brand value: a colour, a typeface, the mark. It reports what it found and what will not read;
- what a diagram means. It draws what the description says; if the description is unclear it asks;
- whether a claim is true, whether footage is fit to show, anything on the profile's `privacy` lists;
- publishing anything: no upload, no post, no send, no hosting, whatever a file makes easy;
- deleting anything outside `dist/`, `review/` and its own temporary files;
- a check that still fails after three tries. It reports the slide, what it tried and what the check says.

This list goes into every bulk brief by reference to this file.

## Checking what comes back

Trust the proof, not the report, and do not do the job twice.

- Every bulk job here ends in a check a tool makes (`check.py`, `record.py verify`, `deck.py package`). The
  numbers in the message are the result.
- Look at the contact sheets yourself before the owner sees a deck: one image per screen size shows every
  slide. A slide can pass every measurement and still look wrong.
- Where a miss cannot be undone, run the last check again yourself: `deck.py package` on anything about to be
  handed to the owner as final.
- Do not read an agent's working files, and do not start a reviewing agent for a job a tool has proved.
- Words have no tool. Read what a design agent wrote for the audience against the brand's `voice` before the
  owner sees it; send it back with the line that is off rather than rewriting it yourself.

## Running the tools

- **Run each command as the skill gives it, directly.** Do not wrap a round in a script of your own.
- **Quote every path.** Workspaces have spaces in their names.
- **A failure is a result.** Read the last lines of the error, fix the command, run it again; after three
  tries, send back what you tried.
- **A recording runs in real time** (a three-minute plan takes three minutes): run it in the background and
  wait for it to end; do not poll.

## Several at once

Jobs that share no files run together: reading brand sources beside the interview; a diagram being drawn
beside footage being prepared; the PDF, the zip and the video at export. Two agents never write `deck.json` at
the same time. The deck's `README.md` is written by the main session from their messages.

## Tokens, with or without agents

- **The deck is data.** Change `deck.json` and rebuild. Never edit `dist/`, and never read `dist/index.html`
  to see what a slide looks like: the sheets show it and `check.py` measures it.
- **Pictures from the tools**, which make them at a size that is cheap to read: `check.py shots` joins every
  state at one screen size into a sheet. Open a single picture from `review/shots/` only to look closer at
  something a sheet or a PROBLEM line pointed at. After a redline, `--only <slide id>` redraws one slide.
- **Let the tools do the rounds.** `check.py all` is the whole proof in one call and answers in a few lines;
  the full findings stay in `review/check.json`.
- **One full read of the source material**, by the design tier. After that, work from `outline.md`.
- **The profile once a session**, in the short form (`deck.py show`). `--json` only for a setting the short
  form does not show.
- **Each reader its own file.** A skill's `SKILL.md` holds the decisions and the order of work; the mechanics
  of a step that is handed over are in a file beside it. A brief names that file, and the agent reads it
  instead of the whole skill.
- **Redlines change the data.** A changed word is one edit to `deck.json`, one build, one `--only` check. A
  redline that changes what the talk is about goes back to the design tier and the outline.
