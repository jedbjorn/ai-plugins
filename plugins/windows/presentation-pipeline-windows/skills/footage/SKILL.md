---
name: footage
description: Plans, prepares and places real footage and pictures in a presentation - what a clip must show to support its slide's claim, how to capture the real product honestly, how to trim, crop and encode recordings so every clip of a kind matches, stills and posters, and the record of what is real, illustrative or edited. Use when a deck has stand-ins to replace, when the owner says "record the demo", "add this video", "add screenshots", "the clip is too long", "crop this", hands over recordings for a deck, or when a clip will not play or does not fit its frame.
argument-hint: "[deck folder] [recordings or pictures]"
---

# Real footage, honestly shown

A slide that shows the product is evidence. This skill makes sure each piece of footage shows what its slide
claims, is what it appears to be, and sits in the deck at the same size and quality as its neighbours.

`P` is the tools folder: `../../tools` relative to the resolved directory containing this SKILL.md. Read [runtime notes](../../runtime.md) first. Quote every path.
On Windows, run these commands in the Bash tool (Git Bash), where `"$P"/deck.py` works as written. In PowerShell, set
`$P` to the same folder and type `python "$P\deck.py"`; write files with a tool's own `--out`, never with `>`.

## The rule

The profile's `evidence.rule` is the owner's own wording; `deck.py show` prints it. Whatever its words, these
hold:

- Footage of the product is the real product doing what it is shown doing.
- A wait may be shortened. A result is never made up, replaced or re-typed.
- Made-up data inside the real product is fine and is said to be made up.
- A drawing of an idea is called an illustration. A planned thing is called planned.
- Edited speed is never presented as measured speed.
- Nothing on the profile's `privacy.never_show` list appears in any frame: check names, addresses, tabs,
  notifications, the clock and the menu bar, not only the middle of the picture.

When a clip cannot honestly show what the slide says, the slide changes, not the clip. Take it back to the
owner.

## Who does what

| Step | Tier |
|---|---|
| 1. What each clip must show | design |
| 2. Capturing | the owner, or a session they authorise; never assumed |
| 3. Preparing the files | bulk |
| 4. Placing and checking | bulk; design looks at the sheets |
| 5. The record | design |

Rules: `../../delegation.md`.

## Steps

### 1. The shot list

```sh
python "$P"/deck.py build "<deck>"      # every stand-in is a WARN line naming its slide
```

For each stand-in, and each slide the outline marks as footage, write in the deck's `README.md`:

- the claim on the slide that the footage supports;
- the smallest real task that shows it: what is asked, what the product does, what changes;
- its shape: a wide screen (a `media` slide) or tall (a `gallery`); and roughly how long;
- the data it will show, and that it is safe to show.

For a product that answers or thinks (an assistant, an agent), a convincing sequence shows the request, the
product working, the result, and one follow-up. Across the clips of a gallery these can be one story in
parts; each clip need not repeat the whole.

### 2. Capturing

The owner records, or says exactly which product, account and data a session may use. A request to make a deck
is not permission to sign in anywhere, to write to a live system, or to reset one. Ask.

Advice for whoever records:

- a clean window at a fixed size (1920 by 1080, or 1600 by 1000 for a `16/10` frame); the same size for every
  clip of a kind; browser zoom up until text is comfortable to read from across a room;
- notifications off; no bookmarks bar; a demonstration account;
- move the pointer deliberately, pause a beat before and after each action, and do not scroll fast;
- record more than is needed at both ends; it is trimmed later;
- if something fails while recording, record it again. Do not cut around a failure to make it look like a
  success.

### 3. Preparing the files

Look at what was supplied before changing anything:

```sh
ffprobe -v error -select_streams v:0 -show_entries stream=codec_name,width,height,pix_fmt,r_frame_rate:format=duration -of default=nw=1 "<file>"
```

Then make each clip a web-playable MP4 in `<deck>/assets/`, silent, at its own proportions:

```sh
# trim (from 4 s, for 22 s), keep the size, make it play in every browser
ffmpeg -ss 4 -t 22 -i "<in>" -an -c:v libx264 -crf 20 -preset slow -pix_fmt yuv420p -movflags +faststart "<deck>/assets/<name>.mp4"

# crop to the part that matters (width:height:left:top), then scale to 1600 wide
…  -vf "crop=1600:1000:160:40,scale=1600:-2"  …

# shorten a wait between 12 s and 31 s to two seconds, keeping what is on either side at real speed
…  -filter_complex "[0:v]trim=0:12,setpts=PTS-STARTPTS[a];[0:v]trim=12:31,setpts=(PTS-STARTPTS)/9.5[b];[0:v]trim=31,setpts=PTS-STARTPTS[c];[a][b][c]concat=n=3[v]" -map "[v]"  …
```

- **Never stretch.** Crop or letterbox; a frame's `aspect` in `deck.json` matches the clip, not the reverse.
- **Keep the product at real speed** while it is doing the thing being shown. Only waits are shortened, and
  the deck's README says which clips have shortened waits.
- **All clips of one `media` slide's tabs share a size**; all items of one `gallery` share an `aspect`.
- **Sound** is removed (`-an`): clips play silent in a deck. Narration belongs to the presenter.
- **Size**: about 1 to 4 MB per ten seconds at `-crf 20` is normal for screen footage. A deck that will be
  emailed stays under the limit the owner names.
- **Pictures**: PNG for screens (sharp text), JPEG for photographs; at least 1600 pixels wide for a frame.

The still shown before a clip plays is made by the build, from one second in. If that frame is empty or
misleading, set `"poster_at": <seconds>` on the item, or supply a `"poster"`.

### 4. Placing and checking

Replace each stand-in in `deck.json` (`"placeholder": …` becomes `"video": "assets/x.mp4"` with its `alt`),
then:

```sh
python "$P"/deck.py build "<deck>"
python "$P"/check.py all "<deck>/dist" --out "<deck>/review"
```

The offline check starts every clip and fails one that does not advance; the runtime check proves the clips
start after their delay and one at a time. Then look at the sheets: can the important part of each clip be read
at 1366 wide? If not, crop tighter; do not hope.

### 5. The record

In the deck's `README.md`, under "What is real, illustrative and planned", one line per clip and picture: what
it is, where it came from, whether its data is fictional, and whether waits were shortened or it was cropped.
No account names, no session details. This is what lets the owner answer "is that real?" in the room, and
what the `export` skill hands over with the deck.
