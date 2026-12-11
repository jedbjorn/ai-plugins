# What has gone wrong before

Each of these happened on a real deck. The tools now catch most of them; the rest are for whoever looks.

**The stages started one second apart and each took one second, so the build had no rests.** "One second
delay, one second draw, one second gap" means starts at 1, 3 and 5 seconds, not 1, 2 and 3. The engine
computes it; `check.py runtime` times it. Do not restate timing in a custom slide's own CSS.

**Short strokes snapped into view at the end of the beat.** One dash length was guessed for every stroke, so
a short line spent most of the beat invisible. Each stroke is now measured on its own. In a hand-drawn SVG,
put `draw` on the stroked shapes themselves, never on a group.

**Rows of a list arrived all at once.** They should come one beat after another, like a diagram's stages.
`points` and `numbers` do this; in a custom slide it is `data-reveal` with `--i` counting up.

**A clip started on a slide the presenter had already left.** The play request resolved after the slide
changed. The engine checks again when it resolves. Never call `play()` on a deck's video from custom markup.

**A clip restarted after the presenter paused it to talk.** A manual pause now cancels automatic playback
until the slide is visited again.

**The arrow keys stopped working after someone clicked a video.** The video had the focus and took the keys.
Navigation is decided before the focused element sees the key.

**Gallery clips were different sizes, so the slide jumped at every change.** One frame, one `aspect` for all
items of a gallery; footage that does not fill it is shown whole inside it.

**Tall phone footage was squeezed into a wide frame.** A `gallery` with `"aspect": "9/16"` or `"4/5"` keeps
it readable. Do not put tall footage in a `media` slide.

**A slide passed every measurement and could not be read.** Small grey labels on a diagram at 1366 wide. The
check now has a floor for text; still look at the 1366 sheet, because legibility is also contrast and crowding.

**The deck worked on the maker's machine and showed a system font at the client's.** The typeface was
installed locally and no file travelled. A font without a file is a `NOTE` at every build; do not send a deck
that still prints it.

**"Works offline" was checked by searching the source for `http`.** A font was cached. The offline check
opens the deck with the network blocked and listens for anything it asks for; `deck.py package` does that
again on the unzipped copy, which is the thing that is sent.

**The zip was made from the working folder and carried review pictures and a recording session's files.**
Packages are made from `dist/` alone.

**A video export showed only the first clip of every gallery and was called complete.** The recorder's plan
lists every slide and every place within it; anything left out is written in the plan, with why.

**A video export was a series of stills.** Clips and builds must be seen moving: the recorder captures the
page over time and its check fails a stretch where a clip should be playing and the picture stands still.

**A slide said more than the product did.** A concept drawing was read as a screenshot. Every picture is real,
illustrative or planned, the deck's README says which, and an illustration is called one on the slide.

**The owner asked for a change to one heading and the whole deck was restyled.** A redline changes what it
names. Anything else noticed along the way is raised as a question.
