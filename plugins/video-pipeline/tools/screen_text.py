#!/usr/bin/env python3
"""Read the on-screen text of a screen recording, with positions, to find and blur personal details.

    screen_text.py read  VIDEO DUMP.json [--fps 3] [--ignore X:Y:W:H[@FROM-TO] ...] [--start T] [--end T]
                         [--threshold 12] [--margin 32] [--full-share 0.5] [--workers N] [--lang eng]
    screen_text.py find  DUMP.json --pattern REGEX [--pattern REGEX ...] [--gap 3] [--brief 3] [--expect-hits]
    screen_text.py boxes DUMP.json [DUMP.json ...] -o OUT.json --pattern REGEX [...] [--pad 6] [--pad-x 0] [--min-size 32]
                         [--pad-time 0.4] [--cover words|line] [--clip FROM TO] [--gap 3]
    screen_text.py show  DUMP.json [--from T] [--to T] [--all] [--positions] [--region X:Y:W:H] [--min-conf N]
                         [--settle 2] [--short]

read   samples FPS frames a second, inverts and doubles each one (small light-on-dark text is otherwise
       missed) and reads it with tesseract (--psm 11, one process per core, OMP_THREAD_LIMIT=1). A frame is
       compared with what was last read, on a grayscale copy at 1/8 size: only the rows of the screen that
       changed are read again (as full-width strips, MARGIN px taller each way), the rest keeps its words,
       and a frame with no change is not read at all. When the strips cover more than FULL_SHARE of the
       height the whole frame is read. --ignore leaves a region out of the comparison (a facecam corner; a
       time range after @ limits it, e.g. 1435:807:485:273@2:10-); it is still read along with any strip
       that crosses it. --threshold is the gray-level change, on the 1/8 copy, that counts as a change.
find   prints, per pattern (case-insensitive), each stretch of time a match is on screen: first and last
       sample it was read in, how many samples in between read it, its text and box. Matching runs on lines
       rebuilt from the words, so a match may span words ("Springfield 12345"); the box covers the matching
       words only. A match that moves (scrolling) is followed; its box is then the area it travelled over.
       --gap (seconds) joins a stretch across samples where the match was not read at the same place: text
       recognition misreads a word now and then ("M seille") while it stays on screen. For the same reason
       a stretch is widened, by up to GAP, over the samples just before and after it in which a line much
       like its own sits in the same place (counted apart as misread). A match read in at
       most BRIEF samples (a menu, a suggestion list) may have been elsewhere, or had company, between
       samples: find prints the read commands that go over those seconds at every frame (--fps 30); give
       boxes all the dumps. Nothing on screen for less than a sample interval is certain to be sampled.
       --expect-hits turns the exit code round: 0 when something is found. Use it on the untouched
       recording first: if the search finds nothing there, it is blind, and a clean result on the masked
       copy means nothing.
boxes  writes the matches as a box list for mask.py: [{"from", "to", "x", "y", "w", "h", "what"}], seconds
       and pixels of the source. Each box is padded by PAD px (PAD + PAD_X left and right) and PAD_TIME
       seconds each side (at least one sample interval; never before 0). Between two samples where a match
       moved, the box covers both positions. Before its first and after its last sample the box also
       covers one step further along its path, when it was moving or when the words around it show the
       page scrolling at that moment. Boxes that overlap in place and time are merged when that
       blurs little extra. --cover line blurs the whole rebuilt line instead of the matching words.
       Boxes are at least MIN_SIZE px each way: ffmpeg's gblur (mask.py) leaves bright green streaks in
       a blurred crop under about 32 px tall.
       --clip FROM TO keeps the boxes within FROM..TO and shifts them to start at 0, for an excerpt cut
       from the source at FROM. Several dumps (a whole read and dense re-reads of parts) give one list.
show   prints what was read between two times as lines of text: the screen at the first sample, then the
       lines that appear (+) and go (-). Re-reads spell lines a little differently, so a line counts as
       new only if it was not read in the last SETTLE seconds, and as gone once it has not been read for
       that long. Lines under 3 letters or digits are left out (--short keeps them); --all prints the
       whole screen at each change instead. Times are seconds or [h:]m:ss.

DUMP.json: {"video", "fps", "width", "height", "duration", "ignore", "stats", "frames": [{"t", "read",
"words"}, ...]}. Each word is [x, y, w, h, confidence 0-100, text] in source pixels. "read" is "full", a
list of [y0, y1] strips read again, or absent; a frame without "words" shows the words of the one before.
Needs ffmpeg and tesseract. Proof that a blur worked: read the masked copy and find nothing with
--expect-hits on the same patterns that find something in the source.
"""
import argparse
import json
import os
import re
import subprocess
import sys
import threading
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from difflib import SequenceMatcher

SCALE = 8          # the comparison copy is 1/SCALE of the frame each way
INVERT = bytes(255 - i for i in range(256))


# ---------- small helpers ----------

def parse_time(s):
    s = s.strip()
    if not s:
        return None
    t = 0.0
    for part in s.split(":"):
        t = t * 60 + float(part)
    return t


def fmt(t):
    h, rest = divmod(t, 3600)
    m, s = divmod(rest, 60)
    return (f"{int(h)}:{int(m):02d}:{s:04.1f}" if h else f"{int(m):02d}:{s:04.1f}")


def parse_region(s):
    x, y, w, h = (int(float(v)) for v in s.split(":"))
    return x, y, w, h


def parse_ignore(s):
    rect, _, span = s.partition("@")
    lo, hi = (None, None)
    if span:
        a, _, b = span.partition("-")
        lo, hi = parse_time(a), parse_time(b)
    return {"rect": list(parse_region(rect)), "from": lo, "to": hi}


def union(a, b):
    x0, y0 = min(a[0], b[0]), min(a[1], b[1])
    x1, y1 = max(a[0] + a[2], b[0] + b[2]), max(a[1] + a[3], b[1] + b[3])
    return (x0, y0, x1 - x0, y1 - y0)


def intersects(a, b, slack=0):
    return (a[0] - slack < b[0] + b[2] and b[0] - slack < a[0] + a[2] and
            a[1] - slack < b[1] + b[3] and b[1] - slack < a[1] + a[3])


def read_exact(f, n):
    buf = bytearray(n)
    view, got = memoryview(buf), 0
    while got < n:
        k = f.readinto(view[got:])
        if not k:
            return None
        got += k
    return buf


# ---------- read ----------

def ocr_strip(strip, width, height, y0, psm, lang):
    """Invert and double a strip of gray pixels, read it with tesseract, return words in frame pixels."""
    inv = strip.translate(INVERT)
    wide = bytearray(2 * len(inv))
    wide[0::2] = inv
    wide[1::2] = inv
    row = 2 * width
    img = bytearray(4 * width * height)
    for r in range(height):
        src = wide[r * row:(r + 1) * row]
        img[2 * r * row:(2 * r + 1) * row] = src
        img[(2 * r + 1) * row:(2 * r + 2) * row] = src
    cmd = ["tesseract", "stdin", "stdout", "--psm", str(psm)] + (["-l", lang] if lang else []) + ["tsv"]
    run = subprocess.run(cmd, input=b"P5\n%d %d\n255\n" % (row, 2 * height) + img, capture_output=True,
                         env=dict(os.environ, OMP_THREAD_LIMIT="1"))
    if run.returncode:   # an unread strip must not pass for an empty one
        raise RuntimeError(f"tesseract failed: {run.stderr.decode('utf-8', 'replace').strip()[:300]}")
    out = run.stdout.decode("utf-8", "replace")
    words = []
    for line in out.splitlines()[1:]:
        f = line.split("\t")
        if len(f) < 12 or f[0] != "5" or not f[11].strip():
            continue
        left, top, w, h = (int(v) for v in f[6:10])
        x, y = left // 2, top // 2 + y0
        words.append([x, y, (left + w + 1) // 2 - x, (top + h + 1) // 2 + y0 - y,
                      round(float(f[10])), f[11].strip()])
    return words


class Comparer:
    """Finds the rows of the 1/8 copy that differ from the reference by more than the threshold.

    Pixels are spread into 16-bit lanes of one big integer, so a whole frame is compared in a few
    integer operations: lane = a - b + 0x7FFF - T has bit 15 set exactly when a - b > T."""

    def __init__(self, sw, sh, threshold):
        self.sw, self.sh, self.n = sw, sh, sw * sh
        k = 0x7FFF - threshold
        self.k = int.from_bytes(bytes([k & 0xFF, k >> 8]) * self.n, "little")
        self.masks = {}

    def lanes(self, small):
        b = bytearray(2 * self.n)
        b[0::2] = small
        return int.from_bytes(b, "little")

    def mask(self, rects):
        key = tuple(map(tuple, rects))
        if key not in self.masks:
            m = bytearray(b"\x00\x80" * self.n)
            for x, y, w, h in rects:
                x0, x1 = max(0, x // SCALE), min(self.sw, -(-(x + w) // SCALE))
                for r in range(max(0, y // SCALE), min(self.sh, -(-(y + h) // SCALE))):
                    m[2 * (r * self.sw + x0):2 * (r * self.sw + x1)] = bytes(2 * (x1 - x0))
            self.masks[key] = int.from_bytes(m, "little")
        return self.masks[key]

    def changed_rows(self, cur, ref, mask):
        f = (((cur + self.k) - ref) | ((ref + self.k) - cur)) & mask
        if not f:
            return []
        flags = f.to_bytes(2 * self.n, "little")[1::2]
        return [r for r in range(self.sh) if flags.find(b"\x80", r * self.sw, (r + 1) * self.sw) >= 0]


def strips_for(rows, sy, margin, height):
    out = []
    for r in rows:
        y0, y1 = max(0, int(r * sy) - margin), min(height, int((r + 1) * sy + 0.999) + margin)
        if out and y0 <= out[-1][1]:
            out[-1][1] = max(out[-1][1], y1)
        else:
            out.append([y0, y1])
    return out


def merge_strip(prev, strips_words, height):
    """Words of a frame where only some strips were read again."""
    keep = [w for w in prev if not any(y0 <= w[1] and w[1] + w[3] <= y1 for (y0, y1), _ in strips_words)]
    for (y0, y1), words in strips_words:
        for w in words:   # a word cut by the strip's edge belongs to the words kept from before
            if (y0 > 0 and w[1] <= y0 + 1) or (y1 < height and w[1] + w[3] >= y1 - 1):
                continue
            keep.append(w)
    return keep


def cmd_read(a):
    started = time.time()
    probe = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                            "stream=width,height:format=duration", "-of", "json", a.video],
                           capture_output=True, text=True, check=True)
    info = json.loads(probe.stdout)
    width, height = info["streams"][0]["width"], info["streams"][0]["height"]
    duration = float(info["format"].get("duration", 0) or 0)
    start = a.start or 0.0
    end = min(a.end, duration) if a.end else duration
    sw, sh = width // SCALE, height // SCALE
    sy = height / sh
    ignores = [parse_ignore(s) for s in a.ignore]
    frame_bytes = width * height

    r_fd, w_fd = os.pipe()
    cmd = ["ffmpeg", "-v", "error", "-nostdin"] + (["-ss", str(start)] if start else [])
    cmd += (["-t", str(end - start)] if a.end else []) + ["-i", a.video]
    # round=up: sample n is the frame at n/fps (the default keeps one up to half an interval later)
    cmd += ["-filter_complex", f"[0:v]fps={a.fps}:round=up,format=gray,split[big][s];[s]scale={sw}:{sh}:flags=area[small]",
            "-map", "[small]", "-flush_packets", "1", "-f", "rawvideo", "pipe:1",
            "-map", "[big]", "-flush_packets", "1", "-f", "rawvideo", f"pipe:{w_fd}"]
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, pass_fds=(w_fd,))
    os.close(w_fd)
    big_in = os.fdopen(r_fd, "rb", buffering=0)

    comparer = Comparer(sw, sh, a.threshold)
    workers = a.workers or max(2, (os.cpu_count() or 4) - 2)
    pool = ThreadPoolExecutor(max_workers=workers)
    slots = threading.BoundedSemaphore(workers * 3)

    def submit(strip, y0, y1):
        slots.acquire()
        fut = pool.submit(ocr_strip, strip, width, y1 - y0, y0, a.psm, a.lang)
        fut.add_done_callback(lambda _: slots.release())
        return fut

    plans, ref_small, ref = [], None, None
    n_full = n_part = rows_read = 0
    next_report = 60.0
    i = 0
    while True:
        small = read_exact(proc.stdout, sw * sh)
        big = read_exact(big_in, frame_bytes) if small is not None else None
        if small is None or big is None:
            break
        t = round(start + i / a.fps, 3)
        cur = comparer.lanes(small)
        if ref is None:
            strips = [[0, height]]
        else:
            active = [g["rect"] for g in ignores
                      if (g["from"] is None or t >= g["from"]) and (g["to"] is None or t < g["to"])]
            rows = comparer.changed_rows(cur, ref, comparer.mask(active))
            strips = strips_for(rows, sy, a.margin, height)
            if sum(y1 - y0 for y0, y1 in strips) > a.full_share * height:
                strips = [[0, height]]
        if not strips:
            plans.append((t, None))
        elif strips == [[0, height]]:
            plans.append((t, [((0, height), submit(bytes(big), 0, height))]))
            ref_small, n_full, rows_read = bytearray(small), n_full + 1, rows_read + height
        else:
            plans.append((t, [((y0, y1), submit(bytes(big[y0 * width:y1 * width]), y0, y1)) for y0, y1 in strips]))
            n_part += 1
            for y0, y1 in strips:
                rows_read += y1 - y0
                r0, r1 = -(-y0 // sy), int(y1 // sy)   # comparison rows wholly inside the strip
                ref_small[int(r0) * sw:r1 * sw] = small[int(r0) * sw:r1 * sw]
        if strips:
            ref = comparer.lanes(ref_small)
        i += 1
        if t - start >= next_report:
            print(f"\r  {fmt(t)} of {fmt(end)}, {n_full + n_part} of {i} frames read", end="", file=sys.stderr)
            next_report += 60.0
    big_in.close()
    proc.stdout.close()
    proc.wait()
    print(file=sys.stderr)
    if proc.returncode:
        sys.exit(f"ffmpeg failed ({proc.returncode})")

    frames, words = [], []
    for t, plan in plans:
        if plan is None:
            frames.append({"t": t})
            continue
        got = [(span, fut.result()) for span, fut in plan]
        if plan[0][0] == (0, height):
            words, read = got[0][1], "full"
        else:
            words, read = merge_strip(words, got, height), [list(span) for span, _ in got]
        words.sort(key=lambda w: (w[1], w[0]))
        frames.append({"t": t, "read": read, "words": words})
    pool.shutdown()

    n = len(frames)
    stats = {"sampled": n, "read_full": n_full, "read_part": n_part,
             "share_of_frames_read": round((n_full + n_part) / max(n, 1), 4),
             "share_of_pixels_read": round(rows_read / max(n * height, 1), 4),
             "seconds": round(time.time() - started, 1), "workers": workers}
    dump = {"video": os.path.basename(a.video), "fps": a.fps, "width": width, "height": height,
            "start": start, "duration": round(end, 3), "threshold": a.threshold, "margin": a.margin,
            "ignore": ignores, "stats": stats, "frames": frames}
    with open(a.dump, "w") as f:
        json.dump(dump, f, separators=(",", ":"), ensure_ascii=False)
    print(f"{n} frames sampled at {a.fps}/s; {n_full + n_part} recognised ({100 * stats['share_of_frames_read']:.1f}%): "
          f"{n_full} whole, {n_part} in strips; {100 * stats['share_of_pixels_read']:.1f}% of the pixels; "
          f"{stats['seconds']} s -> {a.dump}")


# ---------- dump, lines, matches ----------

def load(path):
    with open(path) as f:
        return json.load(f)


def frames_of(dump):
    """(index, t, words, changed) for every sample; changed is False when the words are the previous ones."""
    words = []
    for i, fr in enumerate(dump["frames"]):
        changed = "words" in fr
        if changed:
            words = fr["words"]
        yield i, fr["t"], words, changed


def lines_of(words, min_conf=None, region=None):
    """Rebuild lines: words that share a row and sit close together. Returns [(text, words, spans)]."""
    ws = [w for w in words if (min_conf is None or w[4] >= min_conf) and (region is None or intersects(w, region))]
    rows = []
    for w in sorted(ws, key=lambda w: w[1] + w[3] / 2):
        cy, home = w[1] + w[3] / 2, None
        for row in reversed(rows):
            if row["cy"] < cy - 80:
                break
            overlap = min(row["y1"], w[1] + w[3]) - max(row["y0"], w[1])
            if overlap >= 0.5 * min(w[3], row["y1"] - row["y0"]):
                home = row
                break
        if home is None:
            rows.append({"cy": cy, "y0": w[1], "y1": w[1] + w[3], "words": [w]})
        else:
            home["words"].append(w)
    lines = []
    for row in rows:
        seg = []
        for w in sorted(row["words"], key=lambda w: w[0]):
            if seg:
                p = seg[-1]
                if w[0] - (p[0] + p[2]) > 1.5 * max(p[3], w[3], 6):
                    lines.append(seg)
                    seg = []
            seg.append(w)
        lines.append(seg)
    out = []
    for seg in lines:
        spans, pos = [], 0
        for w in seg:
            spans.append((pos, pos + len(w[5])))
            pos += len(w[5]) + 1
        out.append((" ".join(w[5] for w in seg), seg, spans))
    out.sort(key=lambda l: (l[1][0][1], l[1][0][0]))
    return out


def bbox(words):
    b = tuple(words[0][:4])
    for w in words[1:]:
        b = union(b, w[:4])
    return b


def matches_in(words, patterns):
    found = []
    for text, seg, spans in lines_of(words):
        for p, rx in enumerate(patterns):
            for m in rx.finditer(text):
                hit = [w for w, (s, e) in zip(seg, spans) if s < max(m.end(), m.start() + 1) and e > m.start()]
                if hit:
                    found.append({"p": p, "text": " ".join(w[5] for w in hit), "box": bbox(hit),
                                  "line": bbox(seg), "ltext": text})
    return found


def norm(s):
    return re.sub(r"\W", "", s.lower())


def similar(a, b):
    """Most of the shorter line is found in the longer one (a line may pick up a neighbour)."""
    a, b = norm(a), norm(b)
    if not a or not b:
        return a == b
    common = sum(m.size for m in SequenceMatcher(None, a, b, autojunk=False).get_matching_blocks())
    return common >= 0.9 * min(len(a), len(b))


def content_shift(before, after, box):
    """How the content around a box moved from one sample to the next (scrolling), from the words both
    show once; (0, 0) when nothing near it is seen moving."""
    near = (box[0] - 400, 0, box[2] + 800, 10 ** 6)
    ones = []
    for ws in (before, after):
        ws = [w for w in ws if len(w[5]) >= 4 and w[4] >= 50 and intersects(w, near)]
        c = Counter(w[5] for w in ws)
        ones.append({w[5]: w for w in ws if c[w[5]] == 1})
    moves = [(b[0] - a[0], b[1] - a[1]) for k, a in ones[0].items()
             if (b := ones[1].get(k)) and abs(b[2] - a[2]) <= 3 and (abs(b[0] - a[0]) > 3 or abs(b[1] - a[1]) > 3)]
    best = max(((sum(1 for n in moves if abs(n[0] - m[0]) <= 3 and abs(n[1] - m[1]) <= 3), m) for m in moves),
               default=(0, (0, 0)))
    return best[1] if best[0] >= 3 else (0, 0)


def tracks_of(dump, patterns, gap):
    """Follow each match from sample to sample; a track is one stretch of one match on screen.
    Each track also gets "shift_in"/"shift_out": how the page moved just before it was first read and
    just after it was last read, so a box can follow a detail that scrolled in or out between samples."""
    max_skip = max(1, round(gap * dump["fps"]))
    done, live, cached, every = [], [], [], []
    for i, t, words, changed in frames_of(dump):
        every.append(words)
        if changed:
            cached = matches_in(words, patterns)
        live_now = []
        for tr in live:
            if i - tr["obs"][-1]["i"] > max_skip:
                done.append(tr)
            else:
                live_now.append(tr)
        live = live_now
        pairs = []
        for mi, m in enumerate(cached):
            for ti, tr in enumerate(live):
                last = tr["obs"][-1]
                if last["p"] != m["p"]:
                    continue
                # the same text on a similar line, shifted along one axis, is the same match scrolling
                same = norm(last["text"]) == norm(m["text"]) and similar(last["ltext"], m["ltext"])
                if intersects(last["box"], m["box"], 4) or (same and (intersects(
                        (last["box"][0], 0, last["box"][2], 1), (m["box"][0], 0, m["box"][2], 1)) or intersects(
                        (0, last["box"][1], 1, last["box"][3]), (0, m["box"][1], 1, m["box"][3])))):
                    d = abs(last["box"][0] - m["box"][0]) + abs(last["box"][1] - m["box"][1]) + (0 if same else 1000)
                    pairs.append((d, mi, ti))
        used_m, used_t = set(), set()
        for d, mi, ti in sorted(pairs):
            if mi in used_m or ti in used_t:
                continue
            used_m.add(mi), used_t.add(ti)
            live[ti]["obs"].append(dict(cached[mi], i=i, t=t))
        for mi, m in enumerate(cached):
            if mi not in used_m:
                live.append({"p": m["p"], "obs": [dict(m, i=i, t=t)]})
    done += live
    lines_at = {}

    def misread(k, o):
        """At sample k, the line of observation o in the same place, read too badly for the pattern."""
        if k not in lines_at:
            lines_at[k] = lines_of(every[k])
        for text, seg, _ in lines_at[k]:
            if intersects(bbox(seg), o["line"], 4) and similar(text, o["ltext"]):
                return dict(o, i=k, t=dump["frames"][k]["t"], ltext=text, near=True)
        return None

    for tr in done:   # widen each stretch over neighbouring samples that hold its line, misread
        for step in (-1, 1):
            for _ in range(max_skip):
                end = tr["obs"][0] if step < 0 else tr["obs"][-1]
                k = end["i"] + step
                o = misread(k, end) if 0 <= k < len(every) else None
                if o is None:
                    break
                tr["obs"].insert(0, o) if step < 0 else tr["obs"].append(o)
    for tr in done:
        first, last = tr["obs"][0], tr["obs"][-1]
        tr["shift_in"] = content_shift(every[first["i"] - 1], every[first["i"]], first["box"]) if first["i"] else (0, 0)
        tr["shift_out"] = (content_shift(every[last["i"]], every[last["i"] + 1], last["box"])
                           if last["i"] + 1 < len(every) else (0, 0))
    done.sort(key=lambda tr: (tr["obs"][0]["t"], tr["p"]))
    return done


def track_text(tr):
    return Counter(o["text"] for o in tr["obs"]).most_common(1)[0][0]


def compile_patterns(pats):
    return [re.compile(p, re.I) for p in pats]


# ---------- find ----------

def cmd_find(a):
    dump = load(a.dump)
    patterns = compile_patterns(a.pattern)
    tracks = tracks_of(dump, patterns, a.gap)
    step = 1 / dump["fps"]
    brief = []
    for tr in tracks:
        obs = tr["obs"]
        t0, t1 = obs[0]["t"], obs[-1]["t"]
        span = round((t1 - t0) * dump["fps"]) + 1
        area = bbox([o["box"] for o in obs])
        moved = any(o["box"][:2] != obs[0]["box"][:2] for o in obs)
        x, y, w, h = obs[0]["box"]
        where = f"x {x}-{x + w} y {y}-{y + h}"
        if moved:
            lx, ly, lw, lh = obs[-1]["box"]
            where += f" .. x {lx}-{lx + lw} y {ly}-{ly + lh} (moves; covers x {area[0]}-{area[0] + area[2]} y {area[1]}-{area[1] + area[3]})"
        read = [o for o in obs if not o.get("near")]
        texts = Counter(o["text"] for o in read)
        variants = "" if len(texts) == 1 else f"  also read as: {', '.join(repr(k) for k in list(texts)[1:4])}"
        line = Counter(o["ltext"] for o in read).most_common(1)[0][0]
        near = [o for o in obs if o.get("near")]
        near = (f"; {len(near)} more where its line is there but misread, e.g. {near[0]['ltext'][:60]!r}"
                if near else "")
        print(f"{fmt(t0)} - {fmt(t1)}  ({t0:.2f}-{t1:.2f} s)  /{a.pattern[tr['p']]}/  {track_text(tr)!r}  {where}  "
              f"matched in {len(read)} of {span} samples{near}{variants}\n    line: {line[:160]!r}")
        if span <= a.brief and dump["fps"] < 30:
            brief.append((max(0.0, t0 - 2), t1 + 2))
    print(f"{len(tracks)} stretches; {len(dump['frames'])} samples at {step:.3f} s")
    if brief:   # on screen for a moment: it may have been elsewhere between samples, or there may be more
        spans = []
        for lo, hi in sorted(brief):
            if spans and lo <= spans[-1][1]:
                spans[-1][1] = max(spans[-1][1], hi)
            else:
                spans.append([lo, hi])
        print("Brief stretches; read them at every frame and give boxes both dumps:")
        ign = " ".join("--ignore " + ":".join(map(str, g["rect"])) + (
            "" if g["from"] is None and g["to"] is None else
            f"@{'' if g['from'] is None else g['from']}-{'' if g['to'] is None else g['to']}")
            for g in dump.get("ignore", []))
        for k, (lo, hi) in enumerate(spans):
            print(f"  screen_text.py read VIDEO dense-{k + 1}.json --fps 30 --start {lo:.1f} --end {hi:.1f} {ign}".rstrip())
    sys.exit(0 if bool(tracks) == a.expect_hits else 1)


# ---------- boxes ----------

def shift(box, dx, dy):
    return (box[0] + dx, box[1] + dy, box[2], box[3])


def track_boxes(tr, cover, pad_t, dump):
    obs = tr["obs"]
    key = "line" if cover == "line" else "box"
    bs = [o[key] for o in obs]
    segs = []

    def moving(b0, b1):
        return abs(b0[0] - b1[0]) > 4 or abs(b0[1] - b1[1]) > 4

    first, last = bs[0], bs[-1]
    if len(bs) > 1 and moving(bs[0], bs[1]):
        first = union(bs[0], shift(bs[0], bs[0][0] - bs[1][0], bs[0][1] - bs[1][1]))
    if len(bs) > 1 and moving(bs[-2], bs[-1]):
        last = union(bs[-1], shift(bs[-1], bs[-1][0] - bs[-2][0], bs[-1][1] - bs[-2][1]))
    if tr["shift_in"] != (0, 0):     # the page moved just before: it came from further back
        first = union(first, shift(bs[0], -tr["shift_in"][0], -tr["shift_in"][1]))
    if tr["shift_out"] != (0, 0):    # the page moved just after: it went that way, maybe out of view
        last = union(last, shift(bs[-1], *tr["shift_out"]))
    segs.append([obs[0]["t"] - pad_t, obs[0]["t"], first])
    for o0, o1, b0, b1 in zip(obs, obs[1:], bs, bs[1:]):
        b = b0 if b0 == b1 else union(b0, b1)
        if segs[-1][2] == b and segs[-1][1] >= o0["t"]:
            segs[-1][1] = o1["t"]
        else:
            segs.append([o0["t"], o1["t"], b])
    segs.append([obs[-1]["t"], obs[-1]["t"] + pad_t, last])
    return segs


def merge_boxes(boxes, slack=1.25):
    def vol(b):
        return b["w"] * b["h"] * max(b["to"] - b["from"], 1e-3)

    changed = True
    while changed:
        changed = False
        boxes.sort(key=lambda b: b["from"])
        out = []
        for b in boxes:
            for o in out:
                if o["to"] + 0.02 < b["from"] or b["to"] + 0.02 < o["from"]:
                    continue
                if not intersects((o["x"], o["y"], o["w"], o["h"]), (b["x"], b["y"], b["w"], b["h"]), 2):
                    continue
                x, y, w, h = union((o["x"], o["y"], o["w"], o["h"]), (b["x"], b["y"], b["w"], b["h"]))
                m = {"from": min(o["from"], b["from"]), "to": max(o["to"], b["to"]), "x": x, "y": y, "w": w, "h": h}
                if vol(m) <= slack * (vol(o) + vol(b)):
                    whats = o["what"].split(" / ") + [s for s in b["what"].split(" / ") if s not in o["what"].split(" / ")]
                    o.update(m, what=" / ".join(whats))
                    changed = True
                    break
            else:
                out.append(b)
        boxes = out
    return boxes


def grow(lo, hi, size, limit):
    """Widen lo..hi about its middle to at least size, kept within 0..limit."""
    if hi - lo >= size:
        return lo, hi
    lo = max(0, (lo + hi - size) // 2)
    hi = min(limit, lo + size)
    return max(0, hi - size), hi


def cmd_boxes(a):
    patterns = compile_patterns(a.pattern)
    boxes = []
    for path in a.dump:
        dump = load(path)
        W, H = dump["width"], dump["height"]
        pad_t = max(a.pad_time, 1 / dump["fps"])
        end = dump.get("duration") or dump["frames"][-1]["t"] + 1 / dump["fps"]
        for tr in tracks_of(dump, patterns, a.gap):
            what = f"{track_text(tr)} (pattern {a.pattern[tr['p']]})"
            for t0, t1, (x, y, w, h) in track_boxes(tr, a.cover, pad_t, dump):
                x0, y0 = max(0, x - a.pad - a.pad_x), max(0, y - a.pad)
                x1, y1 = min(W, x + w + a.pad + a.pad_x), min(H, y + h + a.pad)
                x0, x1 = grow(x0, x1, a.min_size, W)
                y0, y1 = grow(y0, y1, a.min_size, H)
                x0, y0 = x0 - x0 % 2, y0 - y0 % 2              # even edges suit 4:2:0 video
                x1, y1 = min(W, x1 + x1 % 2), min(H, y1 + y1 % 2)
                boxes.append({"from": max(0.0, t0), "to": min(end, t1), "x": x0, "y": y0, "w": x1 - x0,
                              "h": y1 - y0, "what": what})
    boxes = merge_boxes(boxes)
    if a.clip:
        lo, hi = parse_time(a.clip[0]), parse_time(a.clip[1])
        boxes = [dict(b, **{"from": max(b["from"], lo) - lo, "to": min(b["to"], hi) - lo})
                 for b in boxes if b["to"] > lo and b["from"] < hi]
    for b in boxes:
        b["from"], b["to"] = int(b["from"] * 100) / 100, -(-b["to"] * 100 // 1) / 100
    boxes.sort(key=lambda b: (b["from"], b["y"], b["x"]))
    with open(a.out, "w") as f:
        f.write("[\n" + ",\n".join("  " + json.dumps(b, ensure_ascii=False) for b in boxes) + "\n]\n")
    for b in boxes:
        print(f"{fmt(b['from'])} - {fmt(b['to'])}  ({b['from']:.2f}-{b['to']:.2f} s)  "
              f"x {b['x']} y {b['y']} w {b['w']} h {b['h']}  {b['what']}")
    print(f"{len(boxes)} boxes -> {a.out}")


# ---------- show ----------

def cmd_show(a):
    dump = load(a.dump)
    lo = parse_time(a.from_) if a.from_ else float("-inf")
    hi = parse_time(a.to) if a.to else float("inf")
    region = parse_region(a.region) if a.region else None
    on, seen, last_t, prev = {}, {}, None, None   # normalised line -> text shown / time last read
    current = set()

    def line_str(text, seg):
        return f"[{seg[0][0]:4d},{seg[0][1]:4d}] {text}" if a.positions else text

    for i, t, words, changed in frames_of(dump):
        if t < lo or t > hi:
            continue
        last_t = t
        out = []
        if changed or prev is None:
            lines = [(text, seg) for text, seg, _ in lines_of(words, a.min_conf, region)
                     if a.short or len(norm(text)) >= 3]
            if a.all:
                if [l[0] for l in lines] != prev:
                    out = [f"   {line_str(text, seg)}" for text, seg in lines]
                prev = [l[0] for l in lines]
            else:
                current = set()
                for text, seg in lines:
                    k = norm(text)
                    if k not in on and (prev is None or t - seen.get(k, -1e9) > a.settle):
                        out.append((" + " if prev is not None else "   ") + line_str(text, seg))
                    on[k] = text
                    current.add(k)
                prev = prev or []
        if not a.all:   # gone: not read for SETTLE seconds
            for k in current:
                seen[k] = t
            for k in [k for k in on if t - seen[k] > a.settle]:
                out.append(" - " + on.pop(k))
        if out:
            print(f"== {fmt(t)}")
            print("\n".join(out))
    if last_t is not None:
        print(f"== {fmt(last_t)}  (last sample in range)")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)

    r = sub.add_parser("read", help="sample a video and read its text, with positions")
    r.add_argument("video"); r.add_argument("dump")
    r.add_argument("--fps", type=float, default=3.0)
    r.add_argument("--ignore", action="append", default=[], metavar="X:Y:W:H[@FROM-TO]")
    r.add_argument("--start", type=parse_time); r.add_argument("--end", type=parse_time)
    r.add_argument("--threshold", type=int, default=12)
    r.add_argument("--margin", type=int, default=32)
    r.add_argument("--full-share", type=float, default=0.5)
    r.add_argument("--workers", type=int)
    r.add_argument("--psm", type=int, default=11)
    r.add_argument("--lang")
    r.set_defaults(fn=cmd_read)

    f = sub.add_parser("find", help="when and where each pattern is on screen")
    f.add_argument("dump")
    f.add_argument("--pattern", "-p", action="append", required=True)
    f.add_argument("--gap", type=float, default=3.0)
    f.add_argument("--brief", type=int, default=3)
    f.add_argument("--expect-hits", action="store_true")
    f.set_defaults(fn=cmd_find)

    b = sub.add_parser("boxes", help="box list for mask.py")
    b.add_argument("dump", nargs="+")
    b.add_argument("--out", "-o", required=True)
    b.add_argument("--pattern", "-p", action="append", required=True)
    b.add_argument("--pad", type=int, default=6)
    b.add_argument("--pad-x", type=int, default=0)
    b.add_argument("--min-size", type=int, default=32)
    b.add_argument("--pad-time", type=float, default=0.4)
    b.add_argument("--cover", choices=["words", "line"], default="words")
    b.add_argument("--clip", nargs=2, metavar=("FROM", "TO"))
    b.add_argument("--gap", type=float, default=3.0)
    b.set_defaults(fn=cmd_boxes)

    s = sub.add_parser("show", help="print the text read between two times")
    s.add_argument("dump")
    s.add_argument("--from", dest="from_"); s.add_argument("--to")
    s.add_argument("--all", action="store_true")
    s.add_argument("--positions", action="store_true")
    s.add_argument("--region")
    s.add_argument("--min-conf", type=float)
    s.add_argument("--settle", type=float, default=2.0)
    s.add_argument("--short", action="store_true")
    s.set_defaults(fn=cmd_show)

    a = ap.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
