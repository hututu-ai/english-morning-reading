"""Build a self-contained projected lesson from a teacher's JSON and media."""
import argparse
import base64
import hashlib
import json
import math
import os
from pathlib import Path
import tempfile
import sys

ROOT = Path(__file__).resolve().parents[1]
FORMATS = {".wav": "audio/wav", ".mp3": "audio/mpeg", ".m4a": "audio/mp4", ".ogg": "audio/ogg"}


def validate(data):
    if not isinstance(data.get("title"), str) or not data["title"].strip() or not data.get("items"):
        raise ValueError("需要课名与至少一条教学材料")
    ids = set()
    for entry in data["items"]:
        for key in ("id", "en", "zh"):
            if not isinstance(entry.get(key), str) or not entry[key].strip():
                raise ValueError(f"缺少有效的 {key}")
        ident, word = entry["id"], entry["en"]
        if ident in ids:
            raise ValueError(f"重复编号 {ident}")
        ids.add(ident)
        if entry.get("kind", "word") not in ("word", "phrase", "sentence", "transfer"):
            raise ValueError(f"{ident} 教学类型无效")
        used = set()
        for group in entry.get("groups", []):
            positions = group["at"]
            if not group["sound"] or not positions or any(type(i) is not int or not 0 <= i < len(word) for i in positions):
                raise ValueError(f"{ident} 拼写位置或音素有误")
            if len(set(positions)) != len(positions) or used.intersection(positions):
                raise ValueError(f"{ident} 拼写位置重复")
            if group.get("clip") and not group.get("credit"):
                raise ValueError(f"{ident} 真人音素缺少来源")
            used.update(positions)
        if any(type(i) is not int or not 0 <= i < len(word) for i in entry.get("stress", [])):
            raise ValueError(f"{ident} 重音标注越界")
        if entry.get("syllables") and "".join(entry["syllables"]) != word:
            raise ValueError(f"{ident} 音节与原拼写不一致")
        if entry.get("phrases") and " ".join(x[0] for x in entry["phrases"]).split() != word.split():
            raise ValueError(f"{ident} 意群与原句不一致")
        syllables = entry.get("syllables", [])
        beats = entry.get("syllableCues", [])
        if beats and (len(beats) != len(syllables) or any(not math.isfinite(t) or t < 0 for t in beats)
                      or any(b <= a for a, b in zip(beats, beats[1:]))):
            raise ValueError(f"{ident} 音节时间点无效")
        indices = entry.get("emphasis", [])
        if any(type(i) is not int or not 0 <= i < len(word.split()) for i in indices):
            raise ValueError(f"{ident} 重点词位置越界")
        cues = entry.get("cues", [])
        if cues and (len(cues) != len(word.split()) or any(not math.isfinite(t) or t < 0 for t in cues)
                     or any(b <= a for a, b in zip(cues, cues[1:]))):
            raise ValueError(f"{ident} 词时间点无效")

    for entry in data["items"]:
        if entry.get("target") and entry["target"] not in ids:
            raise ValueError(f"{entry['id']} 关联词条不存在")


class Assets:
    def __init__(self, source, voice):
        self.folder = source.parent
        self.voice = voice
        self.media = {}
        self.pipeline = None

    def synthesize(self, words):
        import numpy as np
        import soundfile as sf
        from kokoro import KPipeline
        cache = self.folder / ".morning-audio"
        cache.mkdir(exist_ok=True)
        key = hashlib.sha256((self.voice + "\n" + words).encode()).hexdigest()
        path = cache / (key + ".wav")
        if not path.exists():
            if self.pipeline is None:
                self.pipeline = KPipeline(lang_code=self.voice[0])
            chunks = [audio for _, _, audio in self.pipeline(words, voice=self.voice) if audio is not None]
            if not chunks:
                raise ValueError(f"没有生成音频 {words}")
            with tempfile.NamedTemporaryFile(dir=cache, suffix=".wav", delete=False) as temp:
                temp_path = Path(temp.name)
            try:
                sf.write(temp_path, np.concatenate(chunks), 24000)
                os.replace(temp_path, path)
            finally:
                temp_path.unlink(missing_ok=True)
        return path

    def media_id(self, name, words=None):
        if name:
            path = self.folder / name
        elif self.voice and words:
            path = self.synthesize(words)
        else:
            return ""
        payload = path.read_bytes()
        ext = path.suffix.lower()
        if not payload or ext not in FORMATS:
            raise ValueError(f"无法使用的音频 {path.name}")
        key = hashlib.sha256(payload).hexdigest()
        if key not in self.media:
            self.media[key] = "data:" + FORMATS[ext] + ";base64," + base64.b64encode(payload).decode()
        return key


def build(args):
    source = args.source.resolve()
    data = json.loads(source.read_text(encoding="utf-8-sig"))
    validate(data)
    assets = Assets(source, args.voice if args.kokoro else None)
    bank_path = ROOT / "assets/phonemes/catalog.json"
    bank = json.loads(bank_path.read_text()) if bank_path.is_file() else {}
    missing = []
    aligner = None
    if args.align_model:
        from align_audio import Aligner
        vocab = args.align_vocab or args.align_model.with_name("vocab.json")
        aligner = Aligner(args.align_model, vocab)
    for entry in data["items"]:
        original = entry.get("audio")
        if aligner and not original and args.kokoro:
            original = str(assets.synthesize(entry["en"]))
        entry["audio"] = assets.media_id(original, entry["en"])
        if aligner and entry["audio"] and (entry.get("syllables") or entry.get("kind") in ("phrase", "sentence")):
            recording = source.parent / original
            is_sentence = entry.get("kind") in ("phrase", "sentence")
            parts = entry["en"].split() if is_sentence else entry["syllables"]
            times = aligner.starts(recording, parts, is_sentence)
            entry["cues" if is_sentence else "syllableCues"] = times
            entry["cueAudioHash"] = entry["audio"]
        if entry.get("cueAudioHash") and entry["cueAudioHash"] != entry["audio"]:
            raise ValueError(f"{entry['id']} 录音已变更，请重新对齐时间点")
        if not entry["audio"]:
            missing.append(entry["en"])
        for group in entry.get("groups", []):
            known = bank.get("sounds", {}).get(group["sound"])
            if not group.get("clip") and known:
                group["clip"] = str(bank_path.parent / known["file"])
                group["credit"] = known["credit"]
                credits = data.setdefault("audioCredits", [])
                for line in ["独立音素使用美式真人示范。", *bank["credits"]]:
                    if line not in credits:
                        credits.append(line)
            group["clip"] = assets.media_id(group.get("clip"))
    numbers = {}
    for n in range(1, 1 + sum(bool(e.get("quiz", True)) for e in data["items"])):
        numbers[str(n)] = assets.media_id(data.get("numbers", {}).get(str(n)), f"Number {n}.")
        if not numbers[str(n)]:
            missing.append(f"报号 {n}")
    if missing and not args.preview:
        raise ValueError("缺少录音：" + "、".join(missing) + "。提供录音或使用 --kokoro。")
    data.setdefault("accent", "en-US" if args.kokoro and args.voice.startswith("a") else "en-GB")
    data.update(numbers=numbers, media=assets.media, preview=bool(missing))
    template = (ROOT / "assets/player.html").read_text(encoding="utf-8")
    payload = json.dumps(data, ensure_ascii=False).replace("<", "\\u003c")
    if template.count("__LESSON_JSON__") != 1:
        raise ValueError("播放器模板占位符有误")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=args.output.parent, mode="w", encoding="utf-8", delete=False) as f:
        temp = Path(f.name)
        f.write(template.replace("__LESSON_JSON__", payload))
    temp.replace(args.output)
    print(f"{args.output} · {len(data['items'])} 个条目 · {len(assets.media)} 段独立录音")
    if missing:
        print("预览中缺少：" + "、".join(missing))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--kokoro", action="store_true")
    parser.add_argument("--align-model", type=Path)
    parser.add_argument("--align-vocab", type=Path)
    parser.add_argument("--voice", default="bf_emma")
    parser.add_argument("--preview", action="store_true")
    args = parser.parse_args()
    try:
        build(args)
    except (ValueError, OSError, KeyError, TypeError, ImportError) as exc:
        sys.exit(f"生成失败：{exc}")
