"""Create a browser-based, account-free Emma voice preparation page."""
import argparse
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
FIELD = re.compile(r'<script type="application/json" id="lesson">(.*?)</script>', re.S)


def payload(source, dest):
    subprocess.run([sys.executable, str(ROOT / "scripts/build_lesson.py"), str(source),
                    str(dest), "--preview"], check=True, stdout=subprocess.DEVNULL)
    return json.loads(FIELD.search(dest.read_text(encoding="utf-8"))[1])


def build(output, source=None):
    with tempfile.TemporaryDirectory() as temp:
        dest = Path(temp) / "lesson.html"
        bank = payload(ROOT / "assets/review-25.json", dest)
        lesson = payload(source, dest) if source else None
    if lesson and lesson.get("accent", "en-GB") != "en-GB":
        raise ValueError("免登录配音台当前支持 Emma 英音")
    data = {"bank": bank, "lesson": lesson,
            "player": (ROOT / "assets/player.html").read_text(encoding="utf-8")}
    template = (ROOT / "assets/prepare-voice.html").read_text(encoding="utf-8")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(template.replace("__VOICE_DATA__", json.dumps(data, ensure_ascii=False).replace("<", "\\u003c")), encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("output", type=Path)
    parser.add_argument("--lesson", type=Path, help="助手已设计的完整课程 JSON")
    args = parser.parse_args()
    build(args.output, args.lesson)
