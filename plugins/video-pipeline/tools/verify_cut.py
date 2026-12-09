#!/usr/bin/env python3
"""Check a rendered cut by ear, without ears: compare what was meant to be said with what is heard.

    verify_cut.py RESOLVED.json CUT_TRANSCRIPT.json

RESOLVED.json is what cutlist.py resolve wrote (the words each keep should contain).
CUT_TRANSCRIPT.json is transcribe.py run on the rendered cut's audio.

Whisper never transcribes the same audio identically twice, so differences in the middle of a keep are
almost always spelling noise (um/uh, "deep seek"/"deepseek"). Differences within three words of a cut
are the ones to look at: an extra word there means a neighbour leaked in, a missing or shortened word
means the cut clipped it. Those are printed as CUT lines; everything else is counted.
"""
import difflib
import json
import re
import sys

FILLERS = {"um", "uh", "like", "so", "and", "yeah", "oh", "you", "know", "i"}


def norm(w):
    return re.sub(r"[^a-z0-9]", "", w.lower())


def main():
    resolved = json.load(open(sys.argv[1]))
    heard = json.load(open(sys.argv[2]))
    exp, cuts = [], []
    for k in resolved["keeps"]:
        cuts.append((len(exp), k["n"], k["section"]))
        exp += [n for n in (norm(w) for w in k["text"].split()) if n]
    got = [(norm(w["word"]), w["start"]) for s in heard["segments"] for w in s["words"] if norm(w["word"])]
    g = [x[0] for x in got]
    sm = difflib.SequenceMatcher(None, exp, g, autojunk=False)
    noise = flagged = 0
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal":
            continue
        near = [c for c in cuts if abs(c[0] - i1) <= 3 or abs(c[0] - i2) <= 3]
        if not near:
            noise += 1
            continue
        flagged += 1
        t = got[min(j1, len(got) - 1)][1]
        e, h = " ".join(exp[i1:i2]), " ".join(g[j1:j2])
        kind = "leak?" if tag == "insert" else "clipped?" if tag == "delete" or len(h) < len(e) else "differs"
        if tag == "insert" and set(g[j1:j2]) <= FILLERS:
            kind = "leak? (filler)"
        print(f"CUT at {int(t // 60):02d}:{t % 60:04.1f}  keep #{near[0][1]:02d} {near[0][2]:<14} {kind:<15} "
              f"meant {e!r}  heard {h!r}")
    print(f"\n{len(exp)} words meant, {len(g)} heard, match {sm.ratio():.1%}; "
          f"{flagged} differences at cuts, {noise} elsewhere (transcription noise)")


if __name__ == "__main__":
    main()
