"""Both editions must distinguish a clean recording from an unreadable one."""

import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
TOOLS = [ROOT / "plugins" / name / "tools" for name in
         ("arch-linux/video-pipeline", "windows/video-pipeline-windows")]
HEADER = b"level\tpage_num\tblock_num\tpar_num\tline_num\tword_num\tleft\ttop\twidth\theight\tconf\ttext\n"
PAGE = b"1\t1\t0\t0\t0\t0\t0\t0\t100\t40\t-1\t\n"
WORD = b"5\t1\t1\t1\t1\t1\t11\t7\t48\t20\t95.6\tBLUEBIRD\n"


def reader(tools):
    spec = importlib.util.spec_from_file_location("screen_text", tools / "screen_text.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class TesseractOutput(unittest.TestCase):
    def test_request_tsv_without_config_file_and_map_words_back_to_frame(self):
        for tools in TOOLS:
            module = reader(tools)
            with self.subTest(tools=tools), patch.object(module.subprocess, "run") as run:
                result = (HEADER + PAGE + WORD).replace(b"\n", b"\r\r\n")
                run.return_value = subprocess.CompletedProcess([], 0, stdout=result)
                words = module.ocr_strip(bytes(1000), 50, 20, 200, 11, "eng")
                self.assertEqual(words, [[5, 203, 25, 11, 96, "BLUEBIRD"]])
                self.assertEqual(run.call_args.args[0], ["tesseract", "stdin", "stdout", "--psm", "11",
                                                         "-l", "eng", "-c", "tessedit_create_tsv=1"])

    def test_verified_blank_page_is_allowed(self):
        for tools in TOOLS:
            with self.subTest(tools=tools):
                self.assertEqual(reader(tools).parse_tsv(HEADER + PAGE, 0), [])

    def test_unreadable_output_cannot_look_blank_even_on_exit_zero(self):
        for tools in TOOLS:
            module = reader(tools)
            for data in (b"", b"Private label BLUEBIRD\n", HEADER, HEADER + WORD,
                         HEADER + PAGE + b"5\t1", HEADER + PAGE + WORD.replace(b"95.6", b"nan"),
                         HEADER + PAGE + WORD.replace(b"11", b"-1"), HEADER + PAGE + WORD + b"\xff"):
                with self.subTest(tools=tools, data=data), patch.object(module.subprocess, "run") as run:
                    run.return_value = subprocess.CompletedProcess([], 0, stdout=data,
                                                                   stderr=b"read_params_file: Can't open tsv")
                    with self.assertRaisesRegex(RuntimeError, "invalid TSV"):
                        module.ocr_strip(bytes(1000), 50, 20, 0, 11, None)


@unittest.skipUnless(all(shutil.which(p) for p in ("tesseract", "rsvg-convert", "ffmpeg", "ffprobe")),
                     "requires Tesseract, librsvg and FFmpeg")
class Redaction(unittest.TestCase):
    def test_minimal_language_pack_and_actual_mask(self):
        languages = subprocess.check_output(["tesseract", "--list-langs"], text=True, stderr=subprocess.STDOUT)
        folder = re.search(r'"([^"]+)"', languages)
        if not folder or "eng" not in languages.splitlines():
            self.skipTest("requires English Tesseract data")
        for tools in TOOLS:
            if os.name == "nt" and tools == TOOLS[0]:
                continue  # This edition uses POSIX file descriptors.
            with self.subTest(tools=tools), tempfile.TemporaryDirectory() as work:
                root = Path(work)
                data = root / "tessdata"
                data.mkdir()
                shutil.copyfile(Path(folder[1]) / "eng.traineddata", data / "eng.traineddata")

                def run(*cmd, expect=0):
                    result = subprocess.run(cmd, cwd=work, env=dict(os.environ, TESSDATA_PREFIX=str(data)),
                                            text=True, encoding="utf-8", capture_output=True, timeout=60)
                    self.assertEqual(result.returncode, expect, (cmd, result.stdout, result.stderr))
                    return result.stdout

                def screen(*args, **kwargs):
                    return run(sys.executable, "-B", tools / "screen_text.py", *args, **kwargs)

                (root / "mock.svg").write_text(
                    '<svg xmlns="http://www.w3.org/2000/svg" width="1024" height="576">'
                    '<rect width="1024" height="576" fill="#202020"/>'
                    '<g fill="white" font-family="sans-serif">'
                    '<text x="65" y="130" font-size="40">Public meeting notes</text>'
                    '<text x="65" y="275" font-size="36">Private label BLUEBIRD</text></g></svg>',
                    encoding="utf-8")
                run("rsvg-convert", "mock.svg", "-o", "mock.png")
                run("ffmpeg", "-nostdin", "-v", "error", "-loop", "1", "-framerate", "10", "-i", "mock.png",
                    "-f", "lavfi", "-i", "sine=frequency=250", "-t", "3", "-c:v", "libx264",
                    "-pix_fmt", "yuv420p", "-preset", "ultrafast", "-c:a", "aac", "mock.mp4")
                screen("read", "mock.mp4", "source.json", "--fps", "2", "--workers", "2")
                screen("find", "source.json", "--pattern", "BLUEBIRD", "--expect-hits")
                screen("boxes", "source.json", "--pattern", "BLUEBIRD", "--pad", "10", "-o", "boxes.json")
                self.assertTrue(json.loads((root / "boxes.json").read_bytes()))
                run(sys.executable, "-B", tools / "mask.py", "mock.mp4", "boxes.json", "masked.mp4")

                audit = ("--expect", "clean", "--pattern", "BLUEBIRD", "--control", "Public",
                         "--dump", "check.json", "--fps", "2", "--no-dense")
                self.assertIn("CLEAN", screen("audit", "masked.mp4", *audit))
                self.assertIn("reused", screen("audit", "masked.mp4", *audit))
                # A legacy clean scan still has a visible control word. It cannot certify the original.
                cache = root / "check.json"
                stale = json.loads(cache.read_bytes())
                stale.pop("scan")
                cache.write_text(json.dumps(stale), encoding="utf-8")
                self.assertIn("FOUND", screen("audit", "mock.mp4", *audit, expect=1))
                self.assertIn("CLEAN", screen("audit", "masked.mp4", *audit))
                self.assertIn("FOUND", screen("audit", "mock.mp4", *audit, expect=1))


if __name__ == "__main__":
    unittest.main()
