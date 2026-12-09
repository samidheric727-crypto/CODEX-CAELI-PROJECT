import os
import re
import subprocess
import difflib
from pathlib import Path

import numpy as np
import soundfile as sf
import torch
from faster_whisper import WhisperModel
from qwen_tts import Qwen3TTSModel

# Phrase slots in the supplied 43.73-second video.
slots = [
    (0.14, 4.62, "The whole codexcaeli things is 100 legit verified"),
    (4.75, 6.42, "there was a plenty of documents on it"),
    (6.75, 12.50, "they experimented on people with acid they did mind control experiments on people"),
    (12.64, 16.84, "what what did they tell the truth about what did they one they said you know what"),
    (17.26, 23.10, "I know we re liars and we get people killed and we re you know funneling money here and there but what"),
    (23.40, 26.14, "we cant lie about the moonlanding guys"),
    (26.54, 31.43, "and everybody agreed and everybody agreed this one this one we re going to be this is  just what it is is what it is"),
    (32.04, 37.23, "and we re going to give the scientific community ACCES to all the data so everybody knows its verified"),
    (37.54, 40.68, "we re going to have third party people test everything to make sure its verified"),
]
def transcript(path):
    segments, _ = recognizer.transcribe(str(path), language="en", beam_size=3)
    return " ".join(segment.text.strip() for segment in segments).strip()

def words(s):
    return re.findall(r"[a-z0-9]+", s.lower())

recognizer = WhisperModel("base.en", device="cpu", compute_type="int8")
reference = "/tmp/ref.wav"
ref_text = transcript(reference)
model = Qwen3TTSModel.from_pretrained("Qwen/Qwen3-TTS-12Hz-0.6B-Base",
    device_map="cpu", dtype=torch.float32, attn_implementation="eager")
prompt = model.create_voice_clone_prompt(ref_audio=reference, ref_text=ref_text)
# Read the full monologue before applying a single timing adjustment.
reading = """The whole Codex Caeli things is one hundred legit. Verified. There was a plenty of documents on it. They experimented on people with acid. They did mind control experiments on people. What, what did they tell the truth about? What did they one, they said, you know what? I know we're liars, and we get people killed, and we're, you know, funneling money here and there. But what we can't lie about? The moon landing, guys. And everybody agreed. And everybody agreed, this one, this one we're going to be, this is just what it is, is what it is. And we're going to give the scientific community access to all the data so everybody knows it's verified. We're going to have third party people test everything to make sure it's verified."""
torch.manual_seed(91)
wavs, sr = model.generate_voice_clone(text=reading, language="English", voice_clone_prompt=prompt, max_new_tokens=1400)
sf.write("/tmp/natural.wav", wavs[0], sr)
print("CHECK full:",transcript("/tmp/natural.wav"),flush=True)
samples = np.asarray(wavs[0]).squeeze()
active = np.flatnonzero(np.abs(samples) > max(.002, .01*np.max(np.abs(samples))))
if not len(active): raise ValueError("silent generation")
samples = samples[max(0,active[0]-int(sr*.07)):active[-1]+int(sr*.15)+1]
sf.write("/tmp/whole.wav", samples, sr)
target = 42.10
ratio = len(samples)/sr/target
print("Natural speech duration and tempo ratio:",len(samples)/sr,ratio,flush=True)
subprocess.run(["ffmpeg","-v","error","-y","-i","/tmp/whole.wav","-af",f"atempo={ratio},adelay=140,apad","-t","43.730","-ar","48000","/tmp/timeline.wav"],check=True)
