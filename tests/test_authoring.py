"""Exercise an offline teacher-recording build, including failed rebuilds."""
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest

SKILL = Path(__file__).resolve().parents[1] / "english-morning-reading"


class TeacherRecordingTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.directory = Path(self.temp.name)
        self.recording = self.directory / "示范.mp3"
        self.recording.write_bytes((SKILL / "assets/example-audio/rain.mp3").read_bytes())
        self.output = self.directory / "早读.html"
        self.word = {"id": "rain", "en": "rain", "zh": "雨", "audio": self.recording.name}
        self.lesson = {"title": "课堂复习", "items": [self.word]}

    def build(self, *flags):
        source = self.directory / "教材.json"
        source.write_text(json.dumps(self.lesson), encoding="utf-8")
        return subprocess.run([sys.executable, str(SKILL / "scripts/build_lesson.py"),
                               str(source), str(self.output), *flags],
                              capture_output=True, text=True)

    def payload(self):
        match = re.search(r'<script type="application/json" id="lesson">(.*?)</script>',
                          self.output.read_text(encoding="utf-8"), re.S)
        return json.loads(match.group(1))

    def test_reuses_number_audio_in_an_english_lesson(self):
        result = self.build()
        self.assertEqual(result.returncode, 0, result.stderr)
        data = self.payload()
        self.assertFalse(data["preview"])
        self.assertIn(data["numbers"]["1"], data["media"])

    def test_rejects_damaged_audio_and_preserves_last_lesson(self):
        self.assertEqual(self.build().returncode, 0)
        before = self.output.read_bytes()
        self.recording.write_text("An error occurred instead of the audio")
        result = self.build()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("重新导出", result.stderr)
        self.assertEqual(self.output.read_bytes(), before)

    def test_missing_word_audio_is_only_permitted_in_preview(self):
        del self.word["audio"]
        self.assertNotEqual(self.build().returncode, 0)
        self.assertFalse(self.output.exists())
        self.assertEqual(self.build("--preview").returncode, 0)
        self.assertTrue(self.payload()["preview"])

    def test_rejects_settings_outside_classroom_choices(self):
        for key, value in (("repeats", True), ("repeats", 4), ("writingSeconds", 0)):
            with self.subTest(key=key, value=value):
                self.lesson["dictation"] = {key: value}
                result = self.build()
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(key, result.stderr)


if __name__ == "__main__":
    unittest.main()
