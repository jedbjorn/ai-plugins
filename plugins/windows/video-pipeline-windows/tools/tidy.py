#!/usr/bin/env python3
"""Delete what a video folder no longer needs, so drafts do not eat the disk.

    tidy.py VIDEO_FOLDER [VIDEO_FOLDER ...] [--approved rough-cut-vN.mp4] [--published] [--apply]

Without --apply it only lists what would go, with sizes. It works inside content/<video>/ folders only and
never touches edit/ (the edit as data), the review page, source/ or published/.

Always (leftovers of rendering, safe at any time between renders):
    every subfolder of work/ (cut segments, beats, frames, sheets, verify audio, stills)
    files in work/ that are not .json, .txt, .wav or .mp4, and test renders (test*, *guides*)
    thumbnails/face-candidates* once thumbnails/headshot.jpg exists (the headshot has been chosen)
    __pycache__ folders
--approved FILE (the owner approved this cut):
    the other rough-cut-v*.mp4 at the top of the folder and their reports in edit/
--published (the release is accepted and its files are in published/):
    everything in work/ except .json and .txt (the working copies, the audio and the renders can all be made
    again from source/ and edit/ with the commands in the project README)
    a cut at the top of the folder that is byte-for-byte the same as a file under the project's published/

What stays after --published: edit/, paper-edit.html, the transcript and cut list as text, the chosen headshot
and thumbnails. Rejected options (thumbnails not chosen, headshot candidates) are deleted when the choice is
made, by headshots.py pick and by hand; this sweep is for everything else.
"""
import argparse
import glob
import hashlib
import os
import shutil
import sys

KEEP_DRAFT = {".json", ".txt", ".wav", ".mp4"}
KEEP_PUBLISHED = {".json", ".txt"}


def size_of(path):
    if os.path.islink(path) or os.path.isfile(path):
        return os.lstat(path).st_size
    return sum(os.lstat(os.path.join(d, f)).st_size for d, _, files in os.walk(path) for f in files)


def human(n):
    for unit in ("B", "KB", "MB", "GB"):
        if n < 1024 or unit == "GB":
            return f"{n:.0f} {unit}" if unit in ("B", "KB") else f"{n:.1f} {unit}"
        n /= 1024


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def plan(video, approved, published):
    video = os.path.abspath(video)
    if os.path.basename(os.path.dirname(video)) != "content" or not (
            os.path.isdir(os.path.join(video, "edit")) or os.path.isdir(os.path.join(video, "work"))):
        sys.exit(f"{video} is not a video folder (content/<video>/ with edit/ or work/): nothing done")
    out = []  # (path, why)
    work = os.path.join(video, "work")
    keep = KEEP_PUBLISHED if published else KEEP_DRAFT
    if os.path.isdir(work):
        for name in sorted(os.listdir(work)):
            p = os.path.join(work, name)
            ext = os.path.splitext(name)[1].lower()
            if os.path.isdir(p) and not os.path.islink(p):
                out.append((p, "render leftovers"))
            elif ext not in keep:
                out.append((p, "can be made again" if ext in KEEP_DRAFT else "render leftover"))
            elif ext == ".mp4" and (name.startswith("test") or "guides" in name):
                out.append((p, "test render"))
    thumbs = os.path.join(video, "thumbnails")
    if os.path.exists(os.path.join(thumbs, "headshot.jpg")):
        out += [(p, "headshot already chosen") for p in sorted(glob.glob(os.path.join(thumbs, "face-candidates*")))]
    for d, dirs, _ in os.walk(video):
        out += [(os.path.join(d, n), "cache") for n in dirs if n == "__pycache__"]
    cuts = sorted(glob.glob(os.path.join(video, "rough-cut-v*.mp4")))
    if approved and cuts:  # a folder with no rough cuts (a Short's) has nothing to supersede
        ok = os.path.join(video, os.path.basename(approved))
        if ok not in cuts:
            sys.exit(f"--approved {approved}: not one of the cuts in {video}")
        for c in cuts:
            if c != ok:
                out.append((c, "superseded cut"))
                report = os.path.join(video, "edit", os.path.basename(c) + ".overlays.json")
                if os.path.exists(report):
                    out.append((report, "report of a superseded cut"))
    if published:
        gone = {p for p, _ in out}
        shipped = {}
        for f in glob.glob(os.path.join(os.path.dirname(os.path.dirname(video)), "published", "*", "*.mp4")):
            shipped.setdefault(os.path.getsize(f), []).append(f)
        for c in sorted(glob.glob(os.path.join(video, "*.mp4"))):
            if c in gone:
                continue
            same = [f for f in shipped.get(os.path.getsize(c), []) if sha(f) == sha(c)]
            if same:
                out.append((c, f"same file as published/{os.path.relpath(same[0], os.path.join(video, '..', '..', 'published'))}"))
            else:
                print(f"kept    {os.path.relpath(c)}: no identical copy under published/")
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("video", nargs="+")
    ap.add_argument("--approved", help="the cut the owner approved; other rough cuts go")
    ap.add_argument("--published", action="store_true", help="the release is accepted: intermediates go too")
    ap.add_argument("--apply", action="store_true", help="delete; without it, only list")
    a = ap.parse_args()
    total = 0
    for video in a.video:
        items = plan(video, a.approved, a.published)
        for path, why in items:
            n = size_of(path)
            total += n
            print(f"{human(n):>9}  {os.path.relpath(path)}{'/' if os.path.isdir(path) and not os.path.islink(path) else ''}   ({why})")
            if a.apply:
                (shutil.rmtree if os.path.isdir(path) and not os.path.islink(path) else os.remove)(path)
    print(f"{human(total):>9}  {'freed' if a.apply else 'would be freed; nothing deleted (add --apply)'}")


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8")   # Windows pipes default to a narrower code page
    main()
