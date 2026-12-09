#!/usr/bin/env python3
"""Turn a paper edit (phrases to keep) into exact cut points, and render them.

    cutlist.py resolve TRANSCRIPT.json EDIT.json RESOLVED.json [--audio AUDIO_16K.wav]
    cutlist.py render  RESOLVED.json SOURCE_VIDEO OUT.mp4 [--audio-track 0] [--workdir DIR]

    cutlist.py inspect TRANSCRIPT.json AUDIO_16K.wav SECONDS [SECONDS ...]

EDIT.json is a list of keeps, in output order:
    {"section": "Intro", "from": "first words kept", "to": "last words kept", "near": 21, "note": "..."}
    {"section": "Title", "insert": "path/to/title.mp4"}     a finished clip with sound, dropped in whole
`near` is the rough time in seconds of `from`; the match closest to it wins. `to` is the first match
that ends after `from`. Phrases are compared lowercase with punctuation removed, so they can be
copied straight out of transcript.txt.

resolve snaps each cut to the word timestamps (a little air either side, never into a neighbouring
word). Whisper's word times are only good to about a tenth of a second, so with --audio (the same WAV
that was transcribed) each cut is then moved to the nearest quiet instant next to the kept word, which
stops neighbouring words leaking in or word endings being clipped. It writes RESOLVED.json, including the exact words kept so the edit can be proof-read as text.
Word times can still be off by a few tenths around pauses. When verify_cut.py flags a cut, look at it
with inspect (it prints the words and the quiet gaps around a time) and pin the cut by adding
"start_at" or "end_at" (seconds in the source) to that keep.
render cuts each keep frame-accurately, puts a 15 ms audio fade on both sides of every cut, joins them
and normalises loudness.

Paths inside EDIT.json (and inside overlay.py's and vertical.py's spec files) are relative to the video
folder: the folder above the spec when the spec is kept in the video's edit/ folder, else the spec's own folder.
"""
import argparse
import json
import os
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

LEAD, TAIL = 0.12, 0.22  # seconds of air kept before the first / after the last word


def norm(w):
    return re.sub(r"[^a-z0-9]", "", w.lower())


def flat_words(transcript):
    words = []
    for seg in transcript["segments"]:
        for w in seg["words"]:
            n = norm(w["word"])
            if n:
                words.append(dict(start=w["start"], end=w["end"], word=w["word"], n=n))
    return words


def find(words, phrase, after_index=0):
    """All start indexes >= after_index where phrase matches."""
    target = [norm(x) for x in phrase.split()]
    target = [t for t in target if t]
    hits = []
    for i in range(after_index, len(words) - len(target) + 1):
        if all(words[i + k]["n"] == target[k] for k in range(len(target))):
            hits.append((i, i + len(target) - 1))
    return hits


class Audio:
    """Short-window loudness lookups on a 16-bit mono WAV, standard library only."""

    def __init__(self, path):
        import array
        import wave
        with wave.open(path, "rb") as w:
            if w.getnchannels() != 1 or w.getsampwidth() != 2:
                sys.exit(f"{path}: need mono 16-bit WAV")
            self.sr = w.getframerate()
            self.samples = array.array("h")
            self.samples.frombytes(w.readframes(w.getnframes()))

    def energy(self, t, win=0.03):
        a = max(0, int((t - win / 2) * self.sr))
        chunk = self.samples[a:a + int(win * self.sr)]
        return sum(x * x for x in chunk) / max(len(chunk), 1)

    def threshold(self):
        """Energy below which a 30 ms window counts as quiet: midway (in dB) between the room and speech."""
        if not hasattr(self, "_thr"):
            step = int(0.25 * self.sr)
            e = sorted(self.energy(i / self.sr) for i in range(0, len(self.samples), step))
            self._thr = (max(e[len(e) // 10], 1.0) * e[len(e) * 9 // 10]) ** 0.5
        return self._thr

    def edge(self, start, limit, air):
        """Walk from `start` towards `limit` in 10 ms steps and stop at the first quiet instant, then take
        up to `air` seconds more of that quiet. If it never goes quiet, return the quietest instant passed."""
        step = 0.01 if limit >= start else -0.01
        thr, t, best, best_e = self.threshold(), start, start, float("inf")
        while (t - limit) * step <= 0:
            e = self.energy(t)
            if e < best_e:
                best, best_e = t, e
            if e < thr:
                stop = t + (air if step > 0 else -air)
                while (t + step - stop) * step <= 0 and (t + step - limit) * step <= 0 and self.energy(t + step) < thr:
                    t += step
                return t
            t += step
        return best


def cut_points(words, i0, i1, audio=None):
    """Where to cut so that words[i0..i1] are kept whole: (start, end) in seconds. Also used by vertical.py."""
    prev_end = words[i0 - 1]["end"] if i0 else 0.0
    next_start = words[i1 + 1]["start"] if i1 + 1 < len(words) else words[i1]["end"] + 1.0
    start = max(words[i0]["start"] - LEAD, (prev_end + words[i0]["start"]) / 2, 0.0)
    end = min(words[i1]["end"] + TAIL, (words[i1]["end"] + next_start) / 2)
    if audio:
        # trust the word times to a few hundredths; look for quiet between this word and its neighbour
        start = audio.edge(words[i0]["start"] + 0.04, max(prev_end - 0.03, words[i0]["start"] - 0.45, 0.0), LEAD)
        end = audio.edge(words[i1]["end"] - 0.04, min(next_start + 0.03, words[i1]["end"] + 0.45), TAIL)
    return start, end


def tc(t):
    return f"{int(t // 60):02d}:{t % 60:05.2f}"


def resolve(a):
    words = flat_words(json.load(open(a.transcript)))
    edit = json.load(open(a.edit))
    audio = Audio(a.audio) if a.audio else None
    out, problems, total, last_word = [], [], 0.0, -2
    base = spec_base(a.edit)
    for n, k in enumerate(edit, 1):
        if "insert" in k:  # a finished clip (title card, sting) dropped into the cut as it is
            path = os.path.normpath(os.path.join(base, k["insert"]))
            dur = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                                 "-of", "csv=p=0", path]))
            out.append(dict(n=n, section=k["section"], start=0.0, end=round(dur, 3), seconds=round(dur, 2),
                            out_start=round(total, 2), note=k.get("note", ""), visual=k.get("visual", ""),
                            text="", insert=path))
            total += dur
            continue
        starts = find(words, k["from"])
        if not starts:
            problems.append(f"#{n} from not found: {k['from']!r}")
            continue
        i0, _ = min(starts, key=lambda h: abs(words[h[0]]["start"] - k.get("near", 0)))
        if abs(words[i0]["start"] - k.get("near", words[i0]["start"])) > 20:
            problems.append(f"#{n} from matched {tc(words[i0]['start'])}, far from near={k.get('near')}")
        ends = find(words, k["to"], i0)
        if not ends:
            problems.append(f"#{n} to not found after from: {k['to']!r}")
            continue
        i1 = ends[0][1]
        prev_end = words[i0 - 1]["end"] if i0 else 0.0
        start, end = cut_points(words, i0, i1, audio)
        start, end = k.get("start_at", start), k.get("end_at", end)  # hand-set cut points win
        if out and "insert" not in out[-1] and i0 == last_word + 1 and "start_at" not in k:
            # carries straight on from the previous keep: no cut if the words run together, and never overlap
            start = out[-1]["end"] if words[i0]["start"] - prev_end < 0.6 else max(start, out[-1]["end"])
        last_word = i1
        if out and "insert" not in out[-1] and start < out[-1]["end"] - 0.01:
            # keeps listed in source order must not overlap; out-of-order keeps (re-used lines) are fine
            if start > out[-1]["start"]:
                problems.append(f"#{n} overlaps the previous keep")
        text = " ".join(w["word"] for w in words[i0:i1 + 1])
        out.append(dict(n=n, section=k["section"], start=round(start, 3), end=round(end, 3),
                        seconds=round(end - start, 2), out_start=round(total, 2),
                        note=k.get("note", ""), visual=k.get("visual", ""), text=text))
        total += end - start
    json.dump(dict(total_seconds=round(total, 1), keeps=out), open(a.resolved, "w"), indent=1)
    for k in out:
        what = f"[insert] {os.path.basename(k['insert'])}" if "insert" in k else f"{k['text'][:46]} … {k['text'][-40:]}"
        print(f"#{k['n']:02d} {k['section']:<14} {tc(k['start'])}-{tc(k['end'])} {k['seconds']:6.1f}s  {what}")
    sections = {}
    for k in out:
        sections[k["section"]] = sections.get(k["section"], 0) + k["seconds"]
    print("\n" + "  ".join(f"{s} {tc(v)}" for s, v in sections.items()))
    print(f"TOTAL {tc(total)} from {len(out)} keeps")
    for p in problems:
        print("PROBLEM:", p, file=sys.stderr)
    return 1 if problems else 0


def inspect(a):
    """Show the words Whisper placed around a time, and where the audio is actually quiet."""
    words = flat_words(json.load(open(a.transcript)))
    audio = Audio(a.audio)
    thr = audio.threshold()
    for t in a.times:
        lo, hi = t - a.pad, t + a.pad
        print(f"around {t:.2f} ({tc(t)})")
        print("  words:", " ".join(f"{w['word']}@{w['start']:.2f}-{w['end']:.2f}" for w in words if lo <= w["start"] <= hi))
        runs, cur, x = [], None, lo
        while x < hi:
            quiet = audio.energy(x) < thr
            if quiet and cur is None:
                cur = x
            if not quiet and cur is not None:
                runs.append((cur, x)); cur = None
            x += 0.01
        if cur is not None:
            runs.append((cur, hi))
        print("  quiet:", " ".join(f"{a0:.2f}-{b0:.2f}" for a0, b0 in runs if b0 - a0 >= 0.05) or "none")
    return 0


def render(a):
    keeps = json.load(open(a.resolved))["keeps"]
    work = a.workdir or os.path.join(os.path.dirname(os.path.abspath(a.out)), "segments")
    os.makedirs(work, exist_ok=True)

    def one(k):
        dur = k["end"] - k["start"]
        path = os.path.join(work, f"seg-{k['n']:03d}.mkv")
        fade = f"afade=t=in:d=0.015,afade=t=out:st={max(dur - 0.015, 0):.3f}:d=0.015"
        src, track = (k["insert"], 0) if "insert" in k else (a.source, a.audio_track)
        cmd = ["ffmpeg", "-v", "error", "-y", "-ss", f"{k['start']:.3f}", "-i", src, "-t", f"{dur:.3f}",
               "-map", "0:v:0", "-map", f"0:a:{track}", "-vf", "fps=30,scale=1920:1080,format=yuv420p",
               "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-g", "60",
               "-af", fade, "-c:a", "pcm_s16le", "-ar", "48000", "-ac", "2", path]
        subprocess.run(cmd, check=True)
        return path

    with ThreadPoolExecutor(max_workers=4) as ex:
        paths = list(ex.map(one, keeps))
    lst = os.path.join(work, "concat.txt")
    with open(lst, "w") as f:
        for p in paths:
            f.write(f"file '{os.path.abspath(p)}'\n")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst,
                    "-c:v", "copy", "-af", "loudnorm=I=-16:TP=-1.5:LRA=11", "-c:a", "aac", "-b:a", "192k",
                    "-ar", "48000", "-movflags", "+faststart", a.out], check=True)
    print(a.out)
    return 0


def spec_base(path):
    """The folder that paths inside a spec file are relative to: the video folder. Specs live in the video's
    edit/ folder (the video folder is then one up) or, in older projects, in the video folder itself."""
    d = os.path.dirname(os.path.abspath(path))
    return os.path.dirname(d) if os.path.basename(d) == "edit" else d


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("resolve")
    r.add_argument("transcript"); r.add_argument("edit"); r.add_argument("resolved")
    r.add_argument("--audio", help="the WAV that was transcribed; refines cuts to the quietest instant")
    r.set_defaults(fn=resolve)
    i = sub.add_parser("inspect")
    i.add_argument("transcript"); i.add_argument("audio"); i.add_argument("times", type=float, nargs="+")
    i.add_argument("--pad", type=float, default=1.2)
    i.set_defaults(fn=inspect)
    d = sub.add_parser("render")
    d.add_argument("resolved"); d.add_argument("source"); d.add_argument("out")
    d.add_argument("--audio-track", type=int, default=0)
    d.add_argument("--workdir")
    d.set_defaults(fn=render)
    a = ap.parse_args()
    sys.exit(a.fn(a))


if __name__ == "__main__":
    main()
