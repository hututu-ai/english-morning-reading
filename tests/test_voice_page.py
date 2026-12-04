"""Check the no-account preparation download and the customized lesson path."""
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest

REPO = Path(__file__).resolve().parents[1]
SKILL = REPO / "english-morning-reading"


class VoicePreparation(unittest.TestCase):
    def test_standalone_download_matches_generator(self):
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder) / "page.html"
            subprocess.run([sys.executable, str(SKILL / "scripts/prepare_voice.py"), str(output)], check=True)
            self.assertTrue(output.read_bytes() == (REPO / "examples/prepare-voice.html").read_bytes())

    def test_custom_lesson_keeps_teaching_settings(self):
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            source = folder / "source.json"
            source.write_text(json.dumps({"title": "自己的课程", "items": [
                {"id": "rabbit", "en": "rabbit", "zh": "兔子", "quiz": False}],
                "dictation": {"repeats": 1, "writingSeconds": 5}}), encoding="utf-8")
            output = folder / "page.html"
            subprocess.run([sys.executable, str(SKILL / "scripts/prepare_voice.py"),
                            str(output), "--lesson", str(source)], check=True)
            data = json.loads(re.search(r'<script type="application/json" id="data">(.*?)</script>',
                                        output.read_text(encoding="utf-8"), re.S)[1])
            lesson = data["lesson"]
            self.assertEqual(lesson["dictation"]["writingSeconds"], 5)
            self.assertFalse(lesson["items"][0]["quiz"])
            self.assertFalse(lesson["items"][0]["audio"])
            self.assertEqual(len(data["bank"]["numbers"]), 25)
