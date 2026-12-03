"""Test the downloadable lessons from a clean Python environment."""
import base64
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest

REPO = Path(__file__).resolve().parents[1]
SKILL = REPO / "english-morning-reading"


class ClassroomDownloads(unittest.TestCase):
    def test_downloads_match_builder(self):
        for source, filename, cards, quiz in [
            ("example", "phonics", 4, 3),
            ("review-25", "review-25", 28, 25),
        ]:
            with self.subTest(lesson=source), tempfile.TemporaryDirectory() as folder:
                built = Path(folder) / "teacher.html"
                subprocess.run(
                    [sys.executable, "-I", "-S", str(SKILL / "scripts/build_lesson.py"),
                     str(SKILL / f"assets/{source}.json"), str(built)],
                    check=True, capture_output=True,
                )
                self.assertEqual(hashlib.sha256(built.read_bytes()).digest(),
                                 hashlib.sha256((REPO / f"examples/{filename}.html").read_bytes()).digest())
                payload = re.search(r'<script type="application/json" id="lesson">(.+?)</script>',
                                    built.read_text(encoding="utf-8"), re.S)
                data = json.loads(payload[1])
                self.assertFalse(data["preview"])
                self.assertEqual(len(data["items"]), cards)
                self.assertEqual(sum(e.get("quiz", True) for e in data["items"]), quiz)
                self.assertEqual(set(data["numbers"]), {str(i + 1) for i in range(quiz)})
                media = data["media"]
                for key, uri in media.items():
                    self.assertTrue(uri.startswith("data:audio/"))
                    self.assertEqual(hashlib.sha256(base64.b64decode(uri.split(",")[1])).hexdigest(), key)
                for key in data["numbers"].values():
                    self.assertIn(key, media)
                for item in data["items"]:
                    self.assertIn(item["audio"], media)
                    for group in item.get("groups", []):
                        self.assertIn(group["clip"], media)
                    if item.get("cues") or item.get("syllableCues"):
                        self.assertEqual(item["audio"], item["cueAudioHash"])

    def test_teacher_audio_with_bundled_numbers(self):
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder) / "课时.json"
            result = Path(folder) / "早读.html"
            item = {"id": "rain", "en": "rain", "zh": "雨",
                    "audio": str(SKILL / "assets/example-audio/rain.mp3")}
            lesson = {"title": "教师录音", "items": [item],
                      "dictation": {"repeats": 2, "writingSeconds": 10}}
            source.write_text(json.dumps(lesson), encoding="utf-8")
            command = [sys.executable, "-I", "-S", str(SKILL / "scripts/build_lesson.py"),
                       str(source), str(result)]
            env = dict(os.environ, PATH="")
            subprocess.run(command, env=env, check=True, capture_output=True)
            original = result.read_bytes()
            lesson["dictation"]["repeats"] = 0
            source.write_text(json.dumps(lesson), encoding="utf-8")
            rejected = subprocess.run(command, env=env, capture_output=True)
            self.assertNotEqual(rejected.returncode, 0)
            self.assertIn("repeats", rejected.stderr.decode())
            self.assertEqual(result.read_bytes(), original)


if __name__ == "__main__":
    unittest.main()
