#!/usr/bin/env python3
"""Measure a track or make a separate, levelled copy with local FFmpeg.

    audio.py analyze INPUT [--audio-track 0]
    audio.py process INPUT OUTPUT.wav [--start 0 --duration 20] [--cleanup voice]
    audio.py process INPUT OUTPUT.mp4 [--preset youtube] [--loudness -14] [--true-peak -1.5]

Use WAV for excerpts. MP4 copies the first video stream and includes only the selected audio.
The renderers also use these settings, with cleanup on speech before inserts and loudness
measured across the assembled programme.
"""
import argparse
from dataclasses import dataclass
import json
import math
from pathlib import Path
import re
import subprocess
import sys

PRESETS = ("youtube", "off")
CLEANUPS = ("off", "noise", "breaths", "voice")
AAC = ["-c:a", "aac", "-b:a", "192k", "-ar", "48000"]


@dataclass(frozen=True)
class Settings:
    preset: str = "youtube"
    loudness: float = -14
    true_peak: float = -1.5
    cleanup: str = "off"
    breath_threshold: float = -36
    breaths: tuple = ()  # source intervals for this render only

    def __post_init__(self):
        if self.preset not in PRESETS or self.cleanup not in CLEANUPS:
            raise ValueError(f"audio.preset must be one of {PRESETS} and audio.cleanup one of {CLEANUPS}")
        for key, low, high in (("loudness", -70, -5), ("true_peak", -9, 0), ("breath_threshold", -60, -15)):
            value = getattr(self, key)
            if type(value) not in (int, float) or not low <= value <= high:
                raise ValueError(f"audio.{key} must be a number from {low} to {high}")

        previous = 0
        for start, end in self.breaths:
            if not previous <= start < end < math.inf:
                raise ValueError("use non-overlapping --breath START END intervals in source seconds")
            previous = end

    def __str__(self):
        target = "normalization off" if self.preset == "off" else (
            f"{self.preset} {self.loudness:g} LUFS, {self.true_peak:g} dBTP")
        return f"{target}, cleanup {self.cleanup}" + (f", {len(self.breaths)} marked breaths" if self.breaths else "")

    def speech_filter(self, start=0, end=math.inf):
        filters = []
        if self.cleanup in ("noise", "voice"):
            # afftdn delays samples by 25 ms. Flush its tail, then discard the
            # priming samples and undo the timestamp shift without moving the cut.
            filters += ["aresample=48000", "highpass=f=70", "apad=pad_len=1200",
                        "afftdn=nr=6:nf=-48:tn=1:gs=5", "atrim=start_sample=1200", "asetpts=PTS-1200"]
        if self.cleanup in ("breaths", "voice"):
            # Gentle downward expansion, limited to 8 dB even during pauses.
            threshold = 10 ** (self.breath_threshold / 20)
            filters.append(f"agate=threshold={threshold:.8f}:range=0.3981:ratio=2:attack=3:release=150:link=maximum")
        # A loud inhale can sit above the gate. Lower just the marked source
        # interval by 12 dB with ramps inside it, even in a reordered edit.
        dips = []
        for left, right in self.breaths:
            if left >= end or right <= start:
                continue
            a, b = left - start, right - start
            ramp = max(.001, min(.025, (right - left) / 2))
            dips.append(f"clip(min(t-({a:.6f}),{b:.6f}-t)/{ramp},0,1)")
        if dips:
            gain = "1-0.75*(" + "+".join(dips) + ")"
            filters.append(f"asetnsamples=n=96:p=0,volume='{gain}':eval=frame")
        return ",".join(filters) or "anull"


def add_options(parser, speech=True):
    parser.add_argument("--preset", choices=PRESETS, help="normalization preset (default youtube)")
    parser.add_argument("--loudness", type=float, help="integrated loudness target in LUFS")
    parser.add_argument("--true-peak", type=float, help="true peak target in dBTP")
    if speech:
        parser.add_argument("--cleanup", choices=CLEANUPS, help="mic cleanup (voice combines noise and breaths)")
        parser.add_argument("--breath", dest="breaths", action="append", nargs=2, type=float, metavar=("START", "END"),
                            help="lower a marked breath by 12 dB, in source seconds (repeatable)")
        parser.add_argument("--breath-threshold", type=float, help="soft gate threshold in dBFS (default -36)")


def settings(profile, args=None):
    if not isinstance(profile, dict):
        raise ValueError("channel.json must contain an object")
    values = profile.get("audio", {})
    if not isinstance(values, dict):
        raise ValueError("audio must be an object in channel.json")
    keys = {"preset", "cleanup", "loudness", "true_peak", "breath_threshold"}
    unknown = values.keys() - keys
    if unknown:
        raise ValueError("unknown audio setting: " + ", ".join(sorted(unknown)))
    overrides = {k: getattr(args, k) for k in keys if getattr(args, k, None) is not None}
    breaths = tuple(sorted(getattr(args, "breaths", None) or []))
    return Settings(**{**values, **overrides}, breaths=breaths)


def from_args(args):
    import channel
    path = channel.find(".")
    try:
        profile = json.loads(Path(path).read_text(encoding="utf-8")) if path else {}
        return settings(profile, args)
    except (ValueError, OSError) as exc:
        sys.exit(f"audio settings: {exc}")


def measure(inputs, graph="[0:a:0]anull"):
    """Run only the audio graph. Allow a labelled mix in place of a single input."""
    graph = f"{graph},loudnorm=print_format=json[meter]"
    cmd = ["ffmpeg", "-hide_banner", "-nostats", "-nostdin", *inputs,
           "-filter_complex", graph, "-map", "[meter]", "-f", "null", "-"]
    result = subprocess.run(cmd, capture_output=True, encoding="utf-8", errors="replace")
    matches = re.findall(r'\{\s*"input_i"[^{}]*\}', result.stderr)
    if result.returncode or not matches:
        sys.exit("audio measurement failed\n" + "\n".join(result.stderr.splitlines()[-14:]))
    return json.loads(matches[-1])


def report(label, stats):
    if not math.isfinite(float(stats["input_i"])):
        print(f"{label}    loudness unavailable (silent, too quiet or too short), peak {stats['input_tp']} dBTP")
    else:
        print(f"{label}    {stats['input_i']} LUFS, peak {stats['input_tp']} dBTP, range {stats['input_lra']} LU")


def normalize(inputs, config, graph="[0:a:0]anull", *, verbose=True):
    """Apply one measured gain to the full mix so pauses stay quiet."""
    if config.preset == "off":
        return "anull"
    stats = measure(inputs, graph)
    if verbose:
        report("measured", stats)
    loudness, peak = float(stats["input_i"]), float(stats["input_tp"])
    if not math.isfinite(loudness):
        print("Skipping loudness adjustment for unmeasurable audio.", file=sys.stderr)
        return "anull"
    gain = config.loudness - loudness
    volume = f"volume={gain:.2f}dB:precision=double"
    if peak + gain <= config.true_peak:
        return volume
    # Limit at 4x the delivery rate to catch inter-sample peaks. Compensate
    # lookahead and disable automatic makeup gain to keep timing and headroom.
    limit = 10 ** (config.true_peak / 20)
    return (f"{volume},aresample=192000,alimiter=limit={limit:.8f}:attack=5:release=75:"
            "level=false:latency=true,aresample=48000")


def source(path, track, start, duration):
    inputs = (["-ss", str(start)] if start else []) + (
        ["-t", str(duration)] if duration else []) + ["-i", str(path.absolute())]
    stream = f"0:a:{track}"
    return inputs, stream


def export(path, track, out, config, start=0, duration=None, *, verbose=True):
    inputs, stream = source(path, track, start, duration)
    out = out.absolute()
    if out.exists() or out.is_symlink():
        raise ValueError(f"choose a new output file, {out} already exists")
    video = []
    if out.suffix.lower() == ".wav":
        output = ["-c:a", "pcm_s24le", "-ar", "48000"]
    elif out.suffix.lower() == ".mp4" and not start and duration is None:
        video = ["-map", "0:v:0", "-c:v", "copy"]
        output = [*AAC, "-movflags", "+faststart"]
    else:
        raise ValueError("use .wav for audio or excerpts, .mp4 for full video")
    end = start + duration if duration else math.inf
    speech = config.speech_filter(start, end) + ",aformat=sample_rates=48000:channel_layouts=stereo"
    level = normalize(inputs, config, f"[{stream}]{speech}", verbose=verbose)
    cmd = ["ffmpeg", "-nostdin", "-v", "error", "-n", *inputs, *video, "-map", stream,
           "-af", f"{speech},{level}", *output, str(out)]
    if subprocess.run(cmd).returncode:
        sys.exit("audio export failed")
    return measure(["-i", str(out)])


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    subs = parser.add_subparsers(dest="action", required=True)
    analyze = subs.add_parser("analyze", help="measure the original track")
    process = subs.add_parser("process", help="write a new WAV or MP4")
    for sub in (analyze, process):
        sub.add_argument("input", type=Path)
        sub.add_argument("--audio-track", type=int, default=0, help="zero-based audio stream index")
        sub.add_argument("--start", type=float, default=0, help="excerpt start in seconds")
        sub.add_argument("--duration", type=float, help="excerpt duration in seconds")
    process.add_argument("output", type=Path)
    add_options(process)
    args = parser.parse_args()
    if args.audio_track < 0 or not math.isfinite(args.start) or args.start < 0:
        parser.error("use a non-negative audio track and start time")
    if args.duration is not None and (not math.isfinite(args.duration) or args.duration <= 0):
        parser.error("duration must be positive")
    if args.action == "analyze":
        inputs, stream = source(args.input, args.audio_track, args.start, args.duration)
        report("input", measure(inputs, f"[{stream}]anull"))
        return

    config = from_args(args)
    print(config)
    try:
        stats = export(args.input, args.audio_track, args.output, config, args.start, args.duration)
    except ValueError as exc:
        parser.error(str(exc))
    report("output", stats)


if __name__ == "__main__":
    main()
