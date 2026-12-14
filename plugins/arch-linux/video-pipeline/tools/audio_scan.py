#!/usr/bin/env python3
"""Inspect source media locally. Print a bounded summary and keep track details in a reusable report.

    audio_scan.py scan SOURCE... --report work/audio.json [--sources-only] [--json]
    audio_scan.py show work/audio.json [--status review] [--id 3] [--limit 5] [--json]
    audio_scan.py preview work/audio.json 3 work/check-3 [--audio-track 0] [--cleanup voice]
"""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import tempfile

import audio

FORMAT = "video-pipeline/audio-scan/1"
MEDIA = set(".mp4 .mov .mkv .m4v .webm .avi .ts .mts .m2ts .wav .flac .m4a .aac .ogg .opus .mp3".split())
STATUS = ("error", "review", "quiet", "ready", "silent", "no_audio")
PREVIEW_SECONDS = 15


def files(roots, sources_only):
    paths = {}
    for root in roots:
        root = root.absolute()
        if not root.exists():
            raise ValueError(f"missing input {root}")
        directory = root.is_dir()
        for path in (root.rglob("*") if directory else [root]):
            if sources_only and "source" not in path.parts[:-1]:
                continue
            if directory and path.suffix.lower() not in MEDIA:
                continue
            if path.is_file():
                stat = path.stat()
                key = (stat.st_dev, stat.st_ino) if stat.st_ino else path.resolve()
                paths.setdefault(key, path.absolute())
    return sorted(paths.values(), key=str)


def run(cmd):
    proc = subprocess.run(cmd, capture_output=True, encoding="utf-8", errors="replace")
    if proc.returncode:
        errors = (s for s in proc.stderr.splitlines() if not s.startswith(("frame:", "lavfi.")))
        raise ValueError(next(errors, "media read failed")[:250])
    return proc


def preview_start(times, levels):
    """Prefer a window with both a sustained signal and pauses. No speech classification."""
    if len(levels) <= PREVIEW_SECONDS * 10:
        return 0
    threshold = max(-60, max(levels) - 25)
    active = [0]
    for level in levels:
        active.append(active[-1] + (level >= threshold))
    best = None
    left = 0
    for right, t in enumerate(times):
        while left < right and t - times[left] >= PREVIEW_SECONDS:
            left += 1
        count = active[right + 1] - active[left]
        # At 10 blocks/second a useful sample has ~10 s of signal, ~5 s of room.
        score = min(count, 100) + min(right + 1 - left - count, 50)
        if best is None or score > best[0]:
            best = (score, times[left])
    return round(max(0, best[1]), 3)


def track(path, i, stream):
    rate = int(stream["sample_rate"])
    graph = (f"asetnsamples=n={round(rate / 10)}:p=0,"
             "astats=metadata=1:reset=1:measure_perchannel=none:measure_overall=RMS_level+Peak_level,"
             r"ametadata=mode=print:file='pipe\:2'")
    proc = run(["ffmpeg", "-nostdin", "-v", "error", "-xerror", "-threads", "1", "-i", path,
                "-map", f"0:a:{i}", "-af", graph, "-c:a", "pcm_f32le", "-f", "hash", "-hash", "sha256", "-"])
    times, levels, peaks = [], [], []
    for line in proc.stderr.splitlines():
        if line.startswith("frame:"):
            times.append(float(line.split("pts_time:")[-1]))
        elif line.startswith("lavfi.astats.Overall.RMS_level="):
            levels.append(float(line.split("=")[1]))
        elif line.startswith("lavfi.astats.Overall.Peak_level="):
            peaks.append(float(line.split("=")[1]))
    if not levels or len(times) != len(levels) or len(peaks) != len(levels) or not all(map(math.isfinite, times)):
        raise ValueError(f"track {i} has incomplete level data")
    peak = max(peaks)
    if not math.isfinite(peak) and peak != -math.inf:
        raise ValueError(f"track {i} has invalid levels")
    result = dict(index=i, channels=stream["channels"], sample_rate=rate)
    if peak == -math.inf:
        return dict(result, state="silent", peak_dbfs=None)
    # Compare decoded samples as well as timing. Equal loudness alone is insufficient.
    signature = proc.stdout.strip().removeprefix("SHA256=")
    if len(signature) != 64:
        raise ValueError(f"track {i} has no PCM hash")
    ordered = sorted(levels)

    def percentile(p):
        db = ordered[int((len(ordered) - 1) * p)]
        return round(db, 1) if math.isfinite(db) else None

    return dict(result, state="quiet" if peak < -50 else "signal",
                peak_dbfs=round(peak, 2), peak_at=round(times[peaks.index(peak)], 3),
                near_full_scale_blocks=sum(v >= -.3 for v in peaks),
                rms_p10_dbfs=percentile(.1), rms_p90_dbfs=percentile(.9),
                preview_start=preview_start(times, levels), first_pts=times[0], pcm_sha256=signature)


def inspect(path):
    data = json.loads(run(["ffprobe", "-v", "error", "-show_entries",
                           "format=duration:stream=codec_type,sample_rate,channels,width,height,avg_frame_rate",
                           "-of", "json", path]).stdout)
    streams = data.get("streams", [])
    video = next((s for s in streams if s["codec_type"] == "video"), None)
    streams_audio = [s for s in streams if s["codec_type"] == "audio"]
    tracks = [track(path, i, s) for i, s in enumerate(streams_audio)]
    active = [t for t in tracks if t["state"] == "signal"]
    flags = []
    identities = {(t["pcm_sha256"], t["channels"], t["sample_rate"], t["first_pts"]) for t in active}
    if len(active) > 1:
        flags.append("duplicate_audio" if len(identities) == 1 else "choose_track")
    if any(t["near_full_scale_blocks"] for t in active):
        flags.append("check_peaks")
    if active:
        status = "review" if "choose_track" in flags or "check_peaks" in flags else "ready"
    elif any(t["state"] == "quiet" for t in tracks):
        status = "quiet"
    else:
        status = "silent" if tracks else "no_audio"
    return dict(status=status, flags=flags, selected=active[0]["index"] if len(identities) == 1 else None,
                duration=data.get("format", {}).get("duration"),
                video=video, tracks=tracks)


def fingerprint(path):
    stat = path.stat()
    return dict(path=str(path), size=stat.st_size, mtime_ns=stat.st_mtime_ns)


def load(path):
    doc = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(doc, dict) or doc.get("format") != FORMAT or not isinstance(doc.get("files"), list):
        raise ValueError(f"{path} is not a compatible audio scan report")
    return doc["files"]


def scan(args):
    paths = files(args.inputs, args.sources_only)
    if not paths:
        raise ValueError("no media files found")
    dest = args.report
    if dest.suffix.lower() != ".json" or dest.is_symlink() or dest.resolve() in paths:
        raise ValueError("choose a separate .json report path")
    cache = {r["path"]: r for r in load(dest)} if dest.exists() else {}
    dest.parent.mkdir(parents=True, exist_ok=True)

    def one(path):
        stamp = fingerprint(path)
        prior = cache.get(str(path))
        if not args.refresh and prior and prior["status"] != "error" and stamp.items() <= prior.items():
            return prior, True
        try:
            result = inspect(path)
            if fingerprint(path) != stamp:
                raise ValueError("file changed while scanning")
        except (ValueError, KeyError, OSError) as exc:
            result = dict(status="error", error=str(exc), tracks=[], flags=[])
        return {**stamp, **result}, False

    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(one, paths))
    rows = [dict(row, id=i) for i, (row, _) in enumerate(results, 1)]
    with tempfile.NamedTemporaryFile(dir=dest.parent, delete=False, mode="w", encoding="utf-8") as tmp:
        json.dump(dict(format=FORMAT, files=rows), tmp, ensure_ascii=False, allow_nan=False)
    os.replace(tmp.name, dest)
    return rows, sum(hit for _, hit in results)


def summary(rows, args, hits=None):
    counts = Counter(r["status"] for r in rows)
    view = [r for r in rows if not args.status or r["status"] == args.status]
    view.sort(key=lambda r: (STATUS.index(r["status"]), r["id"]))
    items = []
    for row in view[args.offset:args.offset + args.limit]:
        active = [t["index"] for t in row["tracks"] if t["state"] == "signal"]
        items.append(dict(id=row["id"], name=Path(row["path"]).name, status=row["status"],
                          signal=active, selected=row.get("selected"), flags=row["flags"]))
    flags = Counter(f for r in rows for f in r["flags"])
    result = dict(total=len(rows), counts=dict(counts), flags=dict(flags), report=str(args.report), items=items,
                  remaining=max(0, len(view) - args.offset - len(items)))
    if hits is not None:
        result["cached"] = hits
    if args.json:
        print(json.dumps(result, separators=(",", ":")))
    else:
        print(f"{len(rows)} files", *(f"{k}={counts[k]}" for k in STATUS if counts[k]),
              *(f"{k}={v}" for k, v in flags.items()), f"cached={hits}" if hits is not None else "")
        for item in items:
            print(f"#{item['id']} {item['status']} {item['name']}  signal={item['signal']}", *item["flags"])
        print(f"{result['remaining']} more in {args.report}")


def preview(row, args):
    path = Path(row["path"])
    if not fingerprint(path).items() <= row.items():
        raise ValueError("source changed, scan it again")
    index = args.audio_track if args.audio_track is not None else row.get("selected")
    if index is None:
        raise ValueError("no unambiguous active track, check the report and specify --audio-track")
    chosen = next((t for t in row["tracks"] if t["index"] == index), None)
    if not chosen or chosen["state"] == "silent":
        raise ValueError("missing or silent track")
    start = chosen["preview_start"] if args.start is None else args.start
    if not math.isfinite(start) or start < 0 or (row.get("duration") and start >= float(row["duration"])):
        raise ValueError("use a start time inside the recording")
    config = audio.from_args(args)
    if config.cleanup == "off" and args.cleanup is None:
        config = replace(config, cleanup="voice")
    if config.cleanup == "off" and not config.breaths:
        raise ValueError("choose a cleanup or mark a breath to compare")
    result = dict(id=row["id"], track=index, start=start, cleanup=config.cleanup, folder=str(args.folder))
    args.folder.mkdir(parents=True, exist_ok=False, mode=0o700)
    for name, cfg in (("before", replace(config, cleanup="off", breaths=())), ("after", config)):
        stats = audio.export(path, index, args.folder / f"{name}.wav", cfg, start, PREVIEW_SECONDS, verbose=False)
        result[name] = dict(lufs=stats["input_i"], peak_dbtp=stats["input_tp"])
    print(json.dumps(result, separators=(",", ":")))


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    subs = parser.add_subparsers(dest="action", required=True)
    s = subs.add_parser("scan")
    s.add_argument("inputs", nargs="+", type=Path)
    s.add_argument("--report", type=Path, required=True)
    s.add_argument("--sources-only", action="store_true", help="only files under source/ folders")
    s.add_argument("--refresh", action="store_true", help="ignore cached file measurements")
    show = subs.add_parser("show")
    show.add_argument("report", type=Path)
    lookup = show.add_mutually_exclusive_group()
    lookup.add_argument("--id", type=int)
    lookup.add_argument("--file", type=Path, help="look up a current input by path")
    for sub in (s, show):
        sub.add_argument("--status", choices=STATUS)
        sub.add_argument("--limit", type=int, default=5)
        sub.add_argument("--offset", type=int, default=0)
        sub.add_argument("--json", action="store_true")
    pair = subs.add_parser("preview", help="compare two 15-second WAVs in a new folder")
    pair.add_argument("report", type=Path)
    pair.add_argument("id", type=int)
    pair.add_argument("folder", type=Path)
    pair.add_argument("--audio-track", type=int)
    pair.add_argument("--start", type=float)
    audio.add_options(pair)
    args = parser.parse_args()
    if args.action != "preview" and min(args.limit, args.offset) < 0:
        parser.error("--limit and --offset cannot be negative")
    try:
        if args.action == "scan":
            rows, hits = scan(args)
        else:
            rows, hits = load(args.report), None
        if args.action == "show" and args.file:
            path = args.file.resolve()
            match = next((r for r in rows if Path(r["path"]).resolve() == path), None)
            if not match or not fingerprint(Path(match["path"])).items() <= match.items():
                parser.error("file missing from report or changed, scan it again")
            args.id = match["id"]
        if args.action == "scan" or args.id is None:
            summary(rows, args, hits)
            return int(args.action == "scan" and any(r["status"] == "error" for r in rows))
        row = next((r for r in rows if r["id"] == args.id), None)
        if not row:
            parser.error("unknown report id")
        if args.action == "preview":
            return preview(row, args)
        for track_info in row["tracks"]:
            track_info.pop("pcm_sha256", None)
        print(json.dumps(row, separators=(",", ":")))
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    if sys.platform == "win32":
        for stream in (sys.stdout, sys.stderr):
            stream.reconfigure(encoding="utf-8")
    sys.exit(main())
