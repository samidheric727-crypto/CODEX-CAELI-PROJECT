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
sr = 24000
timeline = np.zeros(round(43.73*sr), dtype=np.float32)
for k, (start, end, line) in enumerate(slots):
    spoken = line.replace("we re","we're").replace("cant","can't").replace("ACCES","access").replace("moonlanding","moon landing").replace("codexcaeli","Codex Caeli")
    best = -1
    for attempt in range(2):
        torch.manual_seed(140+k*3+attempt)
        wavs, hz = model.generate_voice_clone(text=spoken, language="English", voice_clone_prompt=prompt, max_new_tokens=480)
        sf.write("/tmp/line.wav", wavs[0], hz)
        decoded=transcript("/tmp/line.wav")
        score=difflib.SequenceMatcher(None,words(spoken),words(decoded)).ratio()
        if score>best:
            best=score
            sf.write("/tmp/best.wav",wavs[0],hz)
            best_text=decoded
        if score >= 0.88: break
    print("CHECK",k,round(best,3),best_text,flush=True)
    y,hz=sf.read("/tmp/best.wav")
    active=np.flatnonzero(np.abs(y)>max(0.003,np.max(np.abs(y))*0.012))
    if len(active)==0: raise ValueError("Empty speech")
    y=y[max(0,active[0]-int(hz*.035)):active[-1]+int(hz*.065)+1]
    sf.write("/tmp/trim.wav",y,hz)
    n=round(end*sr)-round(start*sr)
    speed=len(y)/hz/(end-start)
    subprocess.run(["ffmpeg","-loglevel","error","-y","-i","/tmp/trim.wav","-af",f"rubberband=tempo={speed}:pitch=1","-ar",str(sr),"/tmp/timed.wav"],check=True)
    z,_=sf.read("/tmp/timed.wav")
    if len(z)<n: z=np.pad(z,(0,n-len(z)))
    z=z[:n].copy()
    fade=min(96,len(z)//2)
    z[:fade]*=np.linspace(0,1,fade)
    z[-fade:]*=np.linspace(1,0,fade)
    timeline[round(start*sr):round(end*sr)]=z
sf.write("/tmp/timeline.wav",timeline,sr)
