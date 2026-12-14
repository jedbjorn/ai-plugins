"""Small local fixtures for the model-facing intake and listening tools."""
import array
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
import wave

ROOT = Path(__file__).resolve().parents[1]
TOOLS = ROOT / "plugins/arch-linux/video-pipeline/tools"
WINDOWS = ROOT / "plugins/windows/video-pipeline-windows/tools"


class IntakeTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="audio intake ")
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.source = self.root / "episode/source"
        self.source.mkdir(parents=True)
        self.report = self.root / "work/report.json"

    def tool(self, *args, script="audio_scan.py", tools=TOOLS, code=0):
        proc = subprocess.run([sys.executable, tools / script, *args], cwd=self.root, capture_output=True,
                              encoding="utf-8")
        self.assertEqual(proc.returncode, code, proc.stderr)
        return json.loads(proc.stdout) if proc.stdout else proc.stderr

    def test_identical_tools(self):
        for name in ("audio_scan.py", "audio_gaps.py"):
            self.assertEqual((TOOLS / name).read_bytes(), (WINDOWS / name).read_bytes())

    def test_gap_reel_respects_guard_and_tracks_source_time(self):
        wav = self.root / "test.wav"
        words = [dict(start=0, end=.5), dict(start=1.5, end=2), dict(start=3, end=3.5)]
        samples = array.array("h", [0]) * 56000
        for start, end, value in [(0, .5, 4000), (.9, 1.1, 650), (1.5, 2, 4000),
                                  (2.01, 2.25, 650), (2.45, 2.47, 650), (3, 3.5, 4000)]:
            a, b = round(start * 16000), round(end * 16000)
            samples[a:b] = array.array("h", [value]) * (b - a)
        with wave.open(str(wav), "wb") as w:
            w.setparams((1, 2, 16000, 0, "NONE", ""))
            w.writeframes(samples.tobytes())
        spec = self.root / "transcript.json"
        spec.write_text(json.dumps(dict(duration=3.5, segments=[dict(words=words)])))
        result = self.tool(spec, wav, "listen", script="audio_gaps.py")
        event, = result["intervals"]
        self.assertAlmostEqual(event["start"], .88)
        self.assertAlmostEqual(event["end"], 1.12)
        with wave.open(str(self.root / result["review"])) as review:
            self.assertEqual(review.getframerate(), 16000)
            self.assertTrue(1.4 < review.getnframes() / 16000 < 2)
        self.assertEqual(json.loads((self.root / "listen/index.json").read_text()), [event])
        spec.write_text(json.dumps(dict(duration=30, segments=[dict(words=words)])))
        self.tool(spec, wav, "other", script="audio_gaps.py", code=2)
        self.assertFalse((self.root / "other").exists())

    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "requires FFmpeg")
    def test_scan_classification_cache_and_preview(self):
        def media(path, *sounds):
            cmd = ["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=s=32x32:d=2"]
            for sound in sounds:
                cmd.extend(["-f", "lavfi", "-i", sound])
            for i in range(len(sounds) + 1):
                cmd.extend(["-map", str(i)])
            subprocess.run([*cmd, "-c:v", "libx264", "-c:a", "pcm_s16le", path], check=True)

        silent = "anullsrc=r=48000:d=2"
        tone = "sine=r=48000:d=2"
        mic = self.source / "01 mic.mkv"
        media(mic, silent, tone, tone)
        media(self.source / "02 separate.mkv", tone, "sine=r=48000:d=2:f=800")
        media(self.source / "03 silent.mkv", silent)
        media(self.source / "04 picture.mkv")
        media(self.root / "ignore.mkv")
        cmd = ["scan", self.root, "--sources-only", "--report", self.report, "--json", "--limit", "1"]
        result = self.tool(*cmd)
        self.assertEqual(result["counts"], dict(ready=1, review=1, silent=1, no_audio=1))
        self.assertEqual(result["flags"], dict(duplicate_audio=1, choose_track=1))
        self.assertEqual(len(result["items"]), 1)
        self.assertEqual(result["items"][0]["id"], 2)
        self.assertIsNone(result["items"][0]["selected"])
        self.assertEqual(self.tool(*cmd, tools=WINDOWS)["cached"], 4)
        one = self.tool("show", self.report, "--id", "1")
        self.assertEqual(one["selected"], 1)
        self.assertEqual(one, self.tool("show", self.report, "--file", mic))
        self.assertNotIn("pcm_sha256", one["tracks"][1])
        self.tool("preview", self.report, "2", "refused", code=2)
        self.tool("preview", self.report, "1", "refused", "--audio-track", "0", code=2)
        self.assertFalse((self.root / "refused").exists())
        preview = self.tool("preview", self.report, "1", "pair")
        for key in ("before", "after"):
            self.assertAlmostEqual(float(preview[key]["lufs"]), -14, delta=.25)
            self.assertTrue((self.root / "pair" / f"{key}.wav").exists())
        self.tool("preview", self.report, "1", "pair", code=2)
        mic.write_bytes(b"bad")
        self.tool("show", self.report, "--file", mic, code=2)
        self.tool("preview", self.report, "1", "stale", code=2)
        result = self.tool(*cmd, code=1)
        self.assertEqual(result["cached"], 3)
        self.assertEqual(result["counts"]["error"], 1)
        self.report.write_text('{"keep":true}')
        self.tool(*cmd, code=2)
        self.assertEqual(self.report.read_text(), '{"keep":true}')
