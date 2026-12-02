"""Map a known English transcript onto its recording with a wav2vec2 CTC model."""
import json
from pathlib import Path
import re
import subprocess

import numpy as np
import onnxruntime as ort


class Aligner:
    def __init__(self, model, vocab):
        self.tokens = json.loads(Path(vocab).read_text())
        options = ort.SessionOptions()
        options.intra_op_num_threads = 2
        self.session = ort.InferenceSession(str(model), sess_options=options,
                                           providers=["CPUExecutionProvider"])

    def starts(self, path, parts, words):
        # Each supplied part is a word or a written syllable from the transcript.
        units = [re.sub("[^A-Z']", "", part.upper()) for part in parts]
        if any(not unit for unit in units):
            raise ValueError(f"{path.name} 对齐前请把数字等非字母词改写为实际读法")
        transcript = ("|" if words else "").join(units)
        labels = [0]
        for letter in transcript:
            labels.extend((self.tokens[letter], 0))
        raw = subprocess.check_output(["ffmpeg", "-v", "error", "-i", str(path),
                                       "-ac", "1", "-ar", "16000", "-f", "f32le", "-"])
        pcm = np.frombuffer(raw, dtype="<f4")
        if pcm.size < 400 or pcm.std() < 1e-5:
            raise ValueError(f"{path.name} 音频过短或静音")
        pcm = (pcm - pcm.mean()) / np.sqrt(pcm.var() + 1e-7)
        scores = self.session.run(None, {"input_values": pcm[None, :]})[0][0]
        nstates = len(labels)
        previous = np.full(nstates, -np.inf)
        previous[0] = 0
        backlinks = np.zeros((len(scores), nstates), dtype=np.int8)
        # CTC transitions can stay, advance once, or skip the intervening blank.
        skip = np.array([i > 1 and labels[i] != 0 and labels[i] != labels[i-2]
                         for i in range(nstates)])
        for frame, score in enumerate(scores):
            once = np.r_[-np.inf, previous[:-1]]
            twice = np.where(skip, np.r_[-np.inf, -np.inf, previous[:-2]], -np.inf)
            choices = np.stack((previous, once, twice))
            backlinks[frame] = choices.argmax(axis=0)
            previous = choices.max(axis=0) + score[labels]
        state = nstates - 2 + int(previous[-1] > previous[-2])
        if not np.isfinite(previous[state]):
            raise ValueError(f"{path.name} 的文字与录音无法对齐")
        states = np.empty(len(scores), dtype=int)
        for frame in range(len(scores)-1, -1, -1):
            states[frame] = state
            state -= backlinks[frame, state]
        starts = []
        offset = 0
        for unit in units:
            # The model's feature stride is 20 ms; place each boundary between
            # neighboring acoustic label peaks, allowing for inter-word silence.
            here = np.flatnonzero(states == 2*offset+1)[0]
            if offset:
                preceding = np.flatnonzero(states == 2*offset-1)[-1]
                here = max(here-3, (here+preceding)//2)
            starts.append(round(max(0, here*.02), 3))
            offset += len(unit) + int(words)
        return starts
