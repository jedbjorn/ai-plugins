"""Synthetic speech edges. No channel footage or transcriber needed."""
import array
import contextlib
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
import wave

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "plugins/arch-linux/video-pipeline/tools"))
import cutlist
import vertical
import verify_cut


class SpeechCuts(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.wav = str(self.root / "source.wav")
        self.words = [dict(word=w, start=a, end=b) for w, a, b in
                      [("first", 0, .3), ("second", .6, 1), ("last", 1.4, 2)]]
        self.transcript = dict(segments=[dict(words=self.words)])

    def audio(self, *runs):
        samples = array.array("h", [0]) * 32000
        for a, b in runs:
            i, j = round(a * 16000), round(b * 16000)
            samples[i:j] = array.array("h", [4000]) * (j - i)
        with wave.open(self.wav, "wb") as out:
            out.setparams((1, 2, 16000, 0, "NONE", ""))
            out.writeframes(samples.tobytes())
        return cutlist.Audio(self.wav)

    def test_wait_for_consonant_after_brief_dip_in_both_directions(self):
        audio = self.audio((0, .3), (.51, .55), (.6, 1), (1.05, 1.1), (1.4, 2))
        a, b = cutlist.cut_points(self.words, 1, 1, audio)
        self.assertTrue(.32 < a < .49)
        self.assertTrue(1.13 < b < 1.38)
        say = vertical.resolve_say(cutlist.flat_words(self.transcript), audio,
                                   {"from": "second", "to": "second"})
        self.assertEqual((a, b), (say["start"], say["end"]))

    def test_no_room_and_recording_limits(self):
        audio = self.audio((0, 2))
        self.words[0]["end"], self.words[2]["start"] = .6, 1
        for source in (audio, None):
            self.assertEqual(cutlist.cut_points(self.words, 1, 1, source), (.6, 1))
        self.assertEqual(cutlist.cut_points(self.words, 0, 2, audio), (0, 2))

    def test_silence_and_long_pause(self):
        audio = self.audio()
        a, b = cutlist.cut_points(self.words, 1, 1, audio)
        self.assertAlmostEqual(a, .6 - cutlist.LEAD)
        self.assertAlmostEqual(b, 1.2)

    def test_pause_beyond_next_word_is_only_a_suggestion(self):
        audio = self.audio((.6, 1.12), (1.3, 2))
        self.words[2]["start"] = 1
        _, end = cutlist.cut_points(self.words, 1, 1, audio)
        self.assertEqual(end, 1)
        keep = dict(n=1, start=.4, end=end, out_start=0, text="second")
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(cutlist.review_joins([keep], self.wav, self.wav, self.root), 1)
        self.assertIn("check pause at 1.2", (self.root / "joins/index.txt").read_text())

    def test_pins_continuity_and_review_audio(self):
        self.audio((0, 2))
        transcript, edit, resolved = (self.root / name for name in ("words", "edit", "resolved"))
        transcript.write_text(json.dumps(self.transcript))
        edit.write_text(json.dumps([{"section": w, "from": w, "to": w,
                                     "start_at": a, "end_at": b}
                                    for w, a, b in [("first", .1, .4), ("second", .4, 1), ("last", 1.5, 1.9)]]))
        keeps, _, errors = cutlist.resolve_edit(transcript, edit, resolved, self.wav)
        self.assertFalse(errors)
        self.assertEqual(keeps[0]["end"], .4)
        self.assertNotIn("t=out", cutlist.fades(keeps, 0))
        self.assertNotIn("t=in", cutlist.fades(keeps, 1))
        self.assertIn("t=out", cutlist.fades(keeps, 1))
        self.assertFalse(cutlist.continuous(keeps[0], dict(keeps[1], out_start=.5)))
        self.assertFalse(cutlist.continuous(keeps[0], dict(keeps[1], insert="card")))
        with contextlib.redirect_stdout(io.StringIO()):
            count = cutlist.review_joins(keeps, self.wav, self.wav, self.root)
        self.assertEqual(count, 3)  # opening, one real jump, closing
        index = (self.root / "joins/index.txt").read_text()
        self.assertNotIn("#01 end_at", index)
        self.assertIn("#02 end_at 1.000", index)
        self.assertIn("#03 start_at 1.500", index)
        with wave.open(str(self.root / "joins/review.wav")) as reel:
            self.assertGreater(reel.getnframes(), 0)

    def test_final_word_or_all_speech_missing(self):
        resolved = dict(keeps=[dict(n=1, section="Intro", text="one two three four five six")])
        for heard in ("one two three four five", ""):
            words = [dict(word=w, start=i) for i, w in enumerate(heard.split())]
            flags, _ = verify_cut.compare(resolved, dict(segments=[dict(words=words)]))
            self.assertEqual(flags[0]["kind"], "clipped?")
