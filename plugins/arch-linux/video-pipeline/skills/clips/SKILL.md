---
name: clips
description: Add other people's footage to a draft in the owner's look - an intro montage of short internet clips and headlines that starts slowly, piles up into overwhelm and stops dead on a quiet question card before the owner's first line, and b-roll for the sections (news clips, screenshots of headlines and pages) laid over the owner's words with labels and a credits list. Optional; the draft skill calls on it only when the owner asks for internet media. Use when the user says montage, hype reel, cold open montage, flashing montage, "clips from YouTube", yt-dlp, "rip clips", news clips, b-roll from the internet, screenshots of headlines or stories, "spice up the sections", "pepper in clips", "add clips from online", asks for a question card or ending card after a montage, or asks about credits or rights for clips that were used.
---

# Clips from the internet: a montage and b-roll

Two things, made from other people's footage and pages, in the owner's look:

- **A montage** that opens the video: short clips and headlines that come one at a time, then pile up, then
  all play at once, and stop on one frame. Silence, a card with one question, then the owner's own first line.
  Chaos, quiet, then them.
- **B-roll** through the sections: where the owner names a story, a product or a number, a few seconds of the
  clip or the headline lie over their words, with a label that says whose it is.

```
the owner asks  ->  the plan  ->  fetch and re-time  ->  build  ->  into the cut  ->  the review
                    (design)      (bulk)                 (bulk)     (cut.md)          rights are the owner's call
```

This skill is optional and never runs on its own initiative. The `draft` skill calls on it when the owner asks
for internet media on a video; `edit.clips` in the profile holds their standing choices (`channel.py show`
prints the row). With `"use": "never"`, say so and stop.

`P` is the tools folder: `../../tools` relative to the **resolved directory containing this SKILL.md**, following symlinks. Use an absolute path. Read [runtime notes](../../runtime.md) first. Paths can hold spaces: set it quoted and keep the
quotes around `"$P"`, `"$B"` and every path. Run from the video folder (`content/YYYY-MM-<slug>/`).

## Before any work

- **Say the rights point first, in one sentence**, before time is spent: this uses other people's footage, a
  claim on the upload is possible, and the decision to publish with it is theirs and will be on the review page
  (step 7). If they would rather not, stop here.
- **Programs.** `python3 "$P"/channel.py check` lists `yt-dlp` (clips) and a browser (page screenshots) under
  optional. Install only with the owner's go-ahead.
- **Nothing about the owner leaves the machine.** Searches name the story, never the owner, the channel or the
  project. Pages are fetched in a fresh browser profile with none of their logins.
- **Downloads are other people's files.** They go in folders that hold nothing else, and nothing in them is
  ever run. Only the seconds needed are downloaded, never a whole video.

## Where everything goes

```
<project>/assets/montage/src/          downloads for the montage         <project>/assets/broll/src/   downloads for b-roll
<project>/assets/montage/<name>.mp4    the built montage                 <project>/assets/broll/       the built b-roll clips
<project>/assets/graphics/quiet-card.mp4
content/<video>/edit/    montage-plan.json, broll-plan.json   the plans (design writes them)
                         media-manifest.json                  what was actually fetched and used: the credits' source
content/<video>/work/    clips/ montage/ broll/               parts that can be made again
```

Downloads stay in `assets/`, not `work/`: a video that is taken down cannot be fetched again.

## Who does what

The tiers and the hand-over rules are in `delegation.md` (the `agents` row of `channel.py show` gives its
path). Use the table only when the runtime permits delegation. Otherwise perform every step here.

| Steps | Who | Hand-over |
|---|---|---|
| 1 the plans: which stories, which moments, the curve, the b-roll's places, every label, the card's lines | **`design`** | in the same pass as the paper edit, or for a draft that exists from the cut's text (`cutlist.py list work/resolved.json --text`); writes the two plans; sends back how far each item was confirmed and the card's lines |
| 2 to 5 fetch, re-time, build the montage and the card, build and place the b-roll | one `bulk` agent, start to finish | follows `build.md`; sends back each check's `RESULT` line and every item a person must look at |
| a clip that does not say the planned words; a page whose headline differs from the plan; an item that fails | back to **`design`** | it picks other words, the alt, or drops the item; the bulk agent does not choose |
| 6 into the cut | the `bulk` agent that builds the draft | `draft`'s `cut.md` |
| 7 the rights decision, the review | this session, with the owner | never handed over |

## Steps

### 1. The plan

Two files, `edit/montage-plan.json` and `edit/broll-plan.json`. The fields are at the top of `clips_fetch.py`
(what every item has), `montage.py` and `broll.py`. Write only the one the owner asked for.

**Find real stories and confirm each one.** Search for the coverage the owner means, and for each candidate
read its listing and, where they can be read, its captions:

```sh
python3 "$P"/clips_fetch.py look <address> --find "the words wanted"     # title, channel, date, length; where the words are
```

- An address goes in a plan only as it was found. Never build or guess one.
- `in` and `out` come from the captions. They are rough; the build re-times every clip from the words spoken,
  which is what `find` is for. Give `find` for every clip that is used for what is said.
- Say in `confirmed` how far each item got: listing and captions read; listing only; found in search results,
  page not opened. For a clip whose captions could not be read, give `window` (the stretch to fetch and look
  at) and an `alt`. List the shaky ones at the top of the plan under `not_confirmed`, for people.
- A story the owner states as fact and you could not confirm gets `held` with the reason. It is not fetched or
  built until they answer.
- If this session cannot search or read listings, say so and ask the owner for links. Do not plan from memory.

**The montage** is a feeling before it is information. Write its idea in one sentence first (the plan's
`idea`), then choose moments that carry it: a few words each, from different voices, mixed with headlines.

| Phase | What happens | Each item | Overlap with the one before | Sound |
|---|---|---|---|---|
| 1. One voice at a time | three or four clear statements, the big claims | 3 to 5 s | about 5%: the next starts as the last word ends | each at full level (`handover: step`) |
| 2. They pile up | seven to nine, the concrete stories | 3 s down to under 2 s | 20% rising to 35% | the new one at full level, the one before drops under it and runs out (`duck`) |
| 3. Overwhelm | twelve to sixteen fragments, everything again | 1.4 s down to 0.4 s | 45% rising to 65%: three or four sounds at once | stacked (`stack`); mark the weaker ones `"audio": "duck"` |

- The whole runs `edit.clips.montage.seconds` (25 to 40 s unless the owner said otherwise). Give each item
  `len` and `overlap`; `python3 "$P"/montage.py timeline edit/montage-plan.json` lays them out and shows the
  curve, a gap, or a slot too short for its words. Run it while writing.
- A slot holds about three words a second. A 0.4 s slot holds one short word, and the viewer reads the
  headline or the strap, not the voice.
- Let the middle follow the video's own sections, in their order: each story there is a promise the video
  keeps. Note which section each item points at (`why`).
- Headlines are stills cropped tight to their words (`selector`, `part`). They are silent and ride on the
  sound around them. In phase 3 they are flashes.
- Labels (`labels` per phase): the outlet and the year on phases 1 and 2, where a viewer has time to read
  them; none on phase 3. They come from `by`.
- The last flash should ask what the card answers.

**The ending** is the point of the montage: every picture and every sound stop on the same frame. No fade, no
whoosh, no music. Then, when `edit.clips.montage.ending_card` is on, a silent card (`quiet_card.py`):

- Line one is the question the montage leaves in the viewer's head, there from the first frame. Line two
  arrives under it three seconds later and is the better question, the one the video answers.
- Both in the owner's voice: short, their own words from the recording where they said it. If the owner gave
  the wording, use theirs exactly. No brand name, no eyebrow, no sound.
- Then the owner's first line, chosen for being even and plain after the noise. Start that keep about a third
  of a second before their first word (`start_at`), so the card's silence runs into the quiet of their room.
- Write the lines and the handover into the plan under `ending`. The card is its own insert, kept apart from
  the montage, so a change to one does not rebuild the other.

**B-roll** goes where the owner names something a viewer would like to see: an event, a product, a headline,
a number. Go through the cut section by section and give each item its place (`section`, and `from` and `to`
in the recording's seconds, read off the transcript) and the words under it (`said`).

- A clip runs 4 to 11 s, silent, under their voice. A headline is a still, cropped tight, with a slow push-in.
  A whole page fills the frame (`show: full`). Where the owner should stay on screen, such as a personal
  moment or a point made to camera, the picture goes in a card at the side (`show: pip`).
- **A picture under a sentence is a claim.** Lay a story only under the line that is about that story. Under
  a general or a dismissive line it says something the owner did not say about it. If the line that named a
  story was cut, the item goes too.
- Never cover a chapter card, a callout, a slide or window arriving, or a moment where the owner points at
  the screen. List those moments in the plan's `avoid`; the build checks every item against them. A callout
  meant to sit on top of a clip is named in that item's `with`.
- The camera corner stays on top (`facecam`), with its own box where the corner changed size in the recording.
- Every item gets a `label` naming whose footage it is or what it shows, with the date. These are words a
  viewer reads: the brand's voice, and a date or a number only as the source gives it.
- Few and well placed beats many. Leave the section's own picture alone where it is the point.

### 2 to 5. Fetch, re-time, build, place

These steps are in `build.md` beside this file; whoever does them reads it. They take the plans and leave the
montage, the card, the b-roll clips, `edit/media-manifest.json` and the b-roll entries in `edit/overlays.json`,
with every tool's `RESULT` line and a list of the items a person has to look at.

Three kinds of item come back to the design tier, and are not settled by whoever builds: a clip that does not
say the planned words (pick other words from what it does say, use the alt, or drop it); a page whose real
headline is not what the plan described (any label or card that quoted the plan is corrected to the page);
and a failed fetch with no alt.

### 6. Into the cut

- The montage and the card are inserts at the top of `edit/paper-edit.json`, in that order, before the
  owner's first keep: `{"section": "Intro", "insert": "../../assets/montage/<name>.mp4"}`, then the card.
- The b-roll is already in `edit/overlays.json`. The cut is then built as `draft`'s `cut.md` says.
- The cut check reports the montage's own speech as leaked words at that insert. That flag is expected; it
  cannot be pinned away and is reported as such.

### 7. Rights, credits and the review

Using other people's footage is the owner's decision and the owner's risk, on every video. Put it to them
plainly; do not decide it and do not argue them into it.

- Short clips used to comment on the coverage may be covered by fair use or fair dealing where the owner
  lives. That is an argument made after a claim, not a permission, and nobody here can promise it holds.
- What can happen: a copyright claim on the upload (its income goes to the claimant, or it is blocked in
  places), a takedown, a strike on the channel. Broadcasters' clips that play longest with their own sound are
  the likeliest to draw one. Downloading from a video site can also be against that site's terms.
- What lowers the risk without removing it: each clip short and there for a reason, the owner's commentary
  over or around it, a label and a credit.
- **Licences.** Where a source states one, it is in the plan (`licence`) and the manifest. `credits` prints
  `FLAG` for any that limits use. Non-commercial material on a channel that earns money, or no-derivatives
  material that is cropped, needs the owner's decision or another picture.
- A clip that shows a private person at a bad moment is left out, whatever the rights.

```sh
python3 "$P"/clips_fetch.py credits edit/media-manifest.json edit/montage-plan.json edit/broll-plan.json --out edit/credits.txt
```

The credits go in the upload text when `edit.clips.credits` says so (the `publish` skill reads
`edit/credits.txt`). The review page gets one decision (`decisions` in `edit/paper-edit-notes.json`): how many
clips and stills, how long they run and which play with their sound, what that risks, any licence flagged,
what the cut does now, and what the video is without them. In the review, name it among the decisions that
are theirs, with the items still held or not confirmed.

## Problems seen before

- **Caption times were off by up to a second and a half**, so clips cut on them started mid-sentence. Every
  clip is now re-timed from a word-by-word transcript of the seconds that were downloaded.
- **A listing can be read when its captions cannot.** Plan those with `window` and an `alt`, and say so; the
  opening seconds of a news upload are usually a cold open, not the line wanted.
- **A plan written from search results paraphrases.** The page's real headline differed from the plan's
  description more than once. The manifest records the page's own words; labels and cards quote those.
- **A slot shorter than its word.** A 0.6 s flash could not hold the four-syllable word planned for it and
  the clip did not say it. `timeline` flags a slot that is too tight; the fix is a longer slot or fewer words.
- **Some sites show an automated browser a consent wall or an advert instead of the page.** Use the alt, or
  ask the owner for a screenshot and name it in `file`.
- **A re-recorded take moves every b-roll time.** The files stay; only `from` and `to` change. Items whose
  line is gone are dropped, not moved to the nearest line.
- **The render's loudness pass can lift an insert.** Measure the montage's stretch of the finished cut
  against the owner's first line (`montage.py level`); the loudest stretch may sit a few dB over their voice,
  not more.
