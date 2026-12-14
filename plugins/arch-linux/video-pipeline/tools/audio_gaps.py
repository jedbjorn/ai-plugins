#!/usr/bin/env python3
"""Make a short listening reel of sounds between words using the existing transcript WAV.

    audio_gaps.py work/transcript.json work/audio.wav work/breaths [--limit 6]

No speech model runs here. A pause can contain a breath, a click or an unrecognised
word. Nothing is attenuated until an editor confirms a source interval.
"""
import argparse
import json
import math
from pathlib import Path
import wave

from cutlist import Audio

STEP = .020
GUARD = .10


def candidates(wav, transcript):
    duration = len(wav.samples) / wav.sr
    if abs(duration - transcript.get("duration", duration)) > .5:
        raise ValueError("use the WAV from this transcription, durations differ")
    words = [(w["start"], w["end"]) for seg in transcript["segments"] for w in seg["words"]]
    if not words:
        raise ValueError("need word timestamps in transcript.json")
    if any(not 0 <= a <= b <= duration + .5 for a, b in words):
        raise ValueError("word times outside the recording")
    # Estimate a speech reference from word centres, then look only in the gaps.
    speech = sorted(wav.energy((a + b) / 2) for a, b in words if b - a >= .04)
    if not speech or not speech[-1]:
        raise ValueError("no measurable speech at word centres")
    reference = max(1, speech[len(speech) * 9 // 10])
    found = []
    last = 0
    for start, end in sorted(words):
        left, right = last + GUARD, start - GUARD
        last = max(end, last)
        if right - left < .24 or right - left > 4:
            continue
        levels = [10 * math.log10(max(wav.energy(left + (i + .5) * STEP, STEP), 1) / reference)
                  for i in range(int((right - left) / STEP))]
        # Require a quiet edge on both sides, excluding very short clicks and
        # speech-level events. Bridge one weak block inside a sustained sound.
        above = [i for i, level in enumerate(levels) if level > -27]
        if not above:
            continue
        first = previous = above[0]
        for i in above[1:] + [len(levels) + 2]:
            if i - previous > 2:
                peak = max(levels[first:previous + 1])
                if (4 <= previous - first + 1 <= 40 and first >= 3 and previous < len(levels) - 3
                        and -25 < peak < -6):
                    a, b = left + (first - 1) * STEP, left + (previous + 2) * STEP
                    found.append((round(peak, 1), round(a, 3), round(b, 3)))
                first = i
            previous = i
    return sorted(found, reverse=True)


def reel(wav, found, folder):
    folder.mkdir(parents=True, exist_ok=False, mode=0o700)
    rows = []
    with wave.open(str(folder / "review.wav"), "wb") as out:
        out.setparams((1, 2, wav.sr, 0, "NONE", ""))
        for peak, start, end in found:
            first = max(0, round((start - .6) * wav.sr))
            last = round((end + .6) * wav.sr)
            rows.append(dict(reel=round(out.tell() / wav.sr, 3), start=start, end=end, relative_db=peak))
            out.writeframes(wav.samples[first:last].tobytes())
            out.writeframes(bytes(round(.35 * wav.sr) * 2))
    (folder / "index.json").write_text(json.dumps(rows, indent=1), encoding="utf-8")
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("transcript", type=Path)
    parser.add_argument("wav")
    parser.add_argument("folder", type=Path)
    parser.add_argument("--limit", type=int, default=6)
    args = parser.parse_args()
    if args.limit < 1:
        parser.error("--limit must be positive")
    try:
        wav = Audio(args.wav)
        if not wav.samples or wav.sr != 16000:
            parser.error("need the non-empty 16 kHz transcription WAV")
        found = candidates(wav, json.loads(args.transcript.read_text(encoding="utf-8")))
        rows = reel(wav, found[:args.limit], args.folder) if found else []
        print(json.dumps(dict(candidates=len(found), review=str(args.folder / "review.wav") if rows else None,
                              intervals=rows), separators=(",", ":")))
    except (OSError, KeyError, TypeError, ValueError, wave.Error) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
