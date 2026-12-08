"""Generate a short English narration with chatterbox-tts and a reference WAV."""
import argparse
from pathlib import Path

import torch
import torchaudio
from chatterbox.tts import ChatterboxTTS


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reference", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--text", default="Forty-three days after her husband's funeral, Lais Cleon disappeared.")
    args = parser.parse_args()
    if not args.reference.is_file():
        parser.error("Reference audio file does not exist.")
    if args.output.exists():
        parser.error("Choose a new output filename.")

    device = "cuda" if torch.cuda.is_available() else "cpu"
    model = ChatterboxTTS.from_pretrained(device=device)
    with torch.inference_mode():
        speech = model.generate(args.text, audio_prompt_path=str(args.reference))
    torchaudio.save(str(args.output), speech.cpu(), model.sr)


if __name__ == "__main__":
    main()
