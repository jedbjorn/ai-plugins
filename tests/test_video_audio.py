"""Offline level, timing and signal checks on generated media."""
import argparse
import array
import json
import math
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
import wave

ROOT = Path(__file__).resolve().parents[1]
LINUX = ROOT / "plugins/arch-linux/video-pipeline"
WINDOWS = ROOT / "plugins/windows/video-pipeline-windows"
sys.path.insert(0, str(LINUX / "tools"))
import audio


class SettingsTests(unittest.TestCase):
    def test_packages_and_old_profiles(self):
        for plugin in (LINUX, WINDOWS):
            profile = json.loads((plugin / "templates/channel.json").read_text())
            self.assertEqual(audio.settings(profile), audio.settings({}))
            self.assertEqual((plugin / "tools/audio.py").read_bytes(), (LINUX / "tools/audio.py").read_bytes())
        settings = audio.settings({})
        self.assertEqual((settings.preset, settings.loudness, settings.true_peak), ("youtube", -14, -1.5))
        self.assertEqual(settings.speech_filter(), "anull")

    def test_overrides_and_invalid_settings(self):
        parser = argparse.ArgumentParser()
        audio.add_options(parser)
        args = parser.parse_args(["--loudness", "-18", "--cleanup", "off", "--breath", "10", "10.5"])
        config = audio.settings({"audio": dict(loudness=-16, cleanup="noise", true_peak=-2)}, args)
        self.assertEqual((config.loudness, config.true_peak, config.cleanup), (-18, -2, "off"))
        self.assertEqual(config.speech_filter(0, 5), "anull")
        self.assertIn("volume", config.speech_filter(9, 15))
        for value in (None, dict(preset="wrong"), dict(cleanup="bad"), dict(loudness=float("nan")),
                      dict(true_peak=1), dict(breath_threshold=False), dict(breaths=[[1, 2]])):
            with self.subTest(value=value), self.assertRaises(ValueError):
                audio.settings({"audio": value})
        with self.assertRaises(ValueError):
            audio.Settings(breaths=((1, 3), (2, 4)))


@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "requires FFmpeg")
class AudioTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="audio checks ")
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.raw = self.root / "source mic.wav"

    def write(self, samples):
        with wave.open(str(self.raw), "wb") as w:
            w.setparams((1, 2, 48000, 0, "NONE", ""))
            w.writeframes(array.array("h", samples).tobytes())

    def tone(self, frequency=500, level=4000):
        return [round(level * math.sin(2 * math.pi * frequency * i / 48000)) for i in range(48000)]

    def run_tool(self, *args, plugin=LINUX, tool="audio.py", success=True):
        result = subprocess.run([sys.executable, plugin / "tools" / tool, *args], cwd=self.root,
                                capture_output=True, text=True)
        self.assertEqual(result.returncode == 0, success, result.stdout + result.stderr)
        return result

    def samples(self, path):
        data = subprocess.check_output(["ffmpeg", "-v", "error", "-i", path, "-ac", "1",
                                        "-ar", "48000", "-f", "s16le", "-"])
        return array.array("h", data)

    def test_loudness_silence_and_no_overwrite(self):
        self.write(self.tone() * 3)
        out = self.root / "finished.wav"
        self.run_tool("process", self.raw, out)
        stats = audio.measure(["-i", out])
        self.assertAlmostEqual(float(stats["input_i"]), -14, delta=.25)
        before = self.raw.read_bytes()
        self.run_tool("process", self.raw, self.raw, success=False)
        self.assertEqual(before, self.raw.read_bytes())
        self.run_tool("process", self.raw, out, success=False)
        self.write([0] * 48000)
        silent = self.root / "silent.wav"
        result = self.run_tool("process", self.raw, silent)
        self.assertIn("Skipping", result.stderr)
        self.assertEqual(max(self.samples(silent)), 0)

    def test_noise_and_breath_reduction_protect_louder_audio_and_timing(self):
        samples = self.tone(30) + self.tone(level=120) + self.tone()
        samples[-200] = 30000  # a transient in the denoiser's final 25 ms
        self.write(samples)
        out = self.root / "clean.wav"
        self.run_tool("process", self.raw, out, "--cleanup", "voice", "--preset", "off", plugin=WINDOWS)
        clean = self.samples(out)
        self.assertEqual(len(clean), len(samples))
        self.assertEqual(clean.index(max(clean)), len(samples) - 200)
        self.assertLess(max(clean[12000:36000]), 1200)
        self.assertLess(max(clean[72000:90000]), 70)
        # FFmpeg maps mono into two equal-power stereo channels.
        self.assertAlmostEqual(max(clean[110000:130000]), 4000 / math.sqrt(2), delta=150)

    def test_source_times_in_preview(self):
        self.write(self.tone() * 3)
        out = self.root / "preview.wav"
        self.run_tool("process", self.raw, out, "--start", "1", "--duration", "1",
                      "--preset", "off", "--breath", "1.25", "1.75")
        samples = self.samples(out)
        self.assertEqual(len(samples), 48000)
        self.assertAlmostEqual(max(samples[16000:32000]), max(samples[40000:]) / 4, delta=10)
        self.assertAlmostEqual(max(samples[40000:]), 4000 / math.sqrt(2), delta=10)

    def test_peak_limiter_keeps_sync(self):
        samples = self.tone(level=1400) * 3
        samples[48000] = 29000
        self.write(samples)
        out = self.root / "limited.wav"
        self.run_tool("process", self.raw, out, "--true-peak", "-3")
        limited = self.samples(out)
        self.assertEqual(len(limited), len(samples))
        self.assertEqual(limited.index(max(limited)), 48000)
        stats = audio.measure(["-i", out])
        self.assertLessEqual(float(stats["input_tp"]), -2.9)
        self.assertAlmostEqual(float(stats["input_i"]), -14, delta=.5)

    def test_multitrack_export_and_draft(self):
        self.write(self.tone() * 2)
        raw = self.root / "source.mp4"
        subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=s=160x90:r=30:d=2",
                        "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo:d=2", "-i", self.raw,
                        "-map", "0:v", "-map", "1:a", "-map", "2:a", "-c:v", "libx264", "-c:a", "aac", raw],
                       check=True)
        self.assertIn("unavailable", self.run_tool("analyze", raw).stdout)
        (self.root / "channel.json").write_text(json.dumps({"audio": {"cleanup": "voice", "loudness": -17}}))
        out = self.root / "result.mp4"
        self.run_tool("process", raw, out, "--audio-track", "1")
        self.assertAlmostEqual(float(audio.measure(["-i", out])["input_i"]), -17, delta=.3)

        def video_hash(path):
            return subprocess.check_output(["ffmpeg", "-v", "error", "-i", path, "-map", "0:v:0",
                                            "-c", "copy", "-f", "md5", "-"])
        self.assertEqual(video_hash(raw), video_hash(out))
        keep = dict(n=1, start=.2, end=1.7, out_start=0, section="Intro")
        (self.root / "resolved.json").write_text(json.dumps({"keeps": [keep]}))
        draft = self.root / "cut.mp4"
        self.run_tool("render", "resolved.json", raw, draft, "--audio-track", "1", "--loudness", "-14",
                      "--breath", ".7", "1.1", tool="cutlist.py")
        self.assertAlmostEqual(float(audio.measure(["-i", draft])["input_i"]), -14, delta=.3)
        samples = self.samples(draft)
        self.assertLess(max(samples[27000:39000]), .35 * max(samples[:15000]))

        # A visual overlay copies the approved mix. A sound effect needs a fresh measurement.
        def overlay(effect):
            item = dict(clip=raw.name, **{"from": .3, "to": 1.2})
            if effect:
                item.update(sound=self.raw.name, sound_gain=4)
            (self.root / "layers.json").write_text(json.dumps([item]))
            result = self.root / f"overlay-{effect}.mp4"
            self.run_tool("resolved.json", draft, "layers.json", result, tool="overlay.py")
            return result
        self.assertEqual(self.samples(overlay(False)), samples)
        self.assertAlmostEqual(float(audio.measure(["-i", overlay(True)])["input_i"]), -17, delta=.3)

    @unittest.skipUnless(shutil.which("rsvg-convert"), "requires SVG rendering for Short labels")
    def test_short_respects_source_mark_and_channel_target(self):
        self.write(self.tone() * 2)
        raw = self.root / "source.mkv"
        subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=s=320x240:r=30:d=2",
                        "-i", self.raw, "-c:v", "libx264", "-c:a", "copy", raw], check=True)
        words = dict(segments=[dict(words=[dict(word="test", start=.4, end=1.4)])])
        beat = dict(say=[{"from": "test", "to": "test", "start_at": .3, "end_at": 1.5}],
                    show=[dict(at=0, frame=[160, 120, 180])])
        reel = dict(source=raw.name, transcript="words.json", beats=[beat])
        (self.root / "words.json").write_text(json.dumps(words))
        (self.root / "reel.json").write_text(json.dumps(reel))
        (self.root / "channel.json").write_text(json.dumps({"audio": {"cleanup": "voice", "loudness": -16}}))
        out = self.root / "short.mp4"
        self.run_tool("reel.json", out, "--brand", LINUX / "templates/brand/brand.json",
                      "--breath", ".7", "1.1", tool="vertical.py")
        self.assertAlmostEqual(float(audio.measure(["-i", out])["input_i"]), -16, delta=.3)
        samples = self.samples(out)
        self.assertLess(max(samples[22500:35000]), .35 * max(samples[:15000]))
