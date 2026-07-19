"""
first_number.py — your very first result, the simple way.

The full research runner (run_benchmark.py) compares four ASR systems, some of
which need API keys and multi-gigabyte downloads. That is the right tool for
the paper and the wrong tool for your first Sunday.

This script does the smallest honest version:

    for each of your clips:
        transcribe it clean (16 kHz)
        squeeze it through a phone line (8 kHz + G.711)
        transcribe that
        measure how much worse the phone line made it

One model (whisper-small, ~460 MB). No API keys. No manifest to hand-write.
Just point it at your two folders.

    python tools/first_number.py --lang pidgin

Folders it expects (make these in Session 3 and 4 of QUICKSTART):

    data/clips/p001.wav   data/clips/p002.wav   ...
    data/gold/p001.txt    data/gold/p002.txt    ...

The clip and its transcript must share a name: p001.wav <-> p001.txt.

License: MIT
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

# Make the harness code importable no matter where you run this from.
REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "paper2_asr_benchmark" / "src"))

import jiwer                                   # noqa: E402
from telephony import apply_condition, CONDITIONS  # noqa: E402


# Whisper's fixed language set. If your language is not here, we route to the
# English decoder and tell you — which is exactly what production does silently.
WHISPER_CODE = {
    "swahili": "sw", "kiswahili": "sw",
    "yoruba": "yo", "yorùbá": "yo",
    "hausa": "ha",
    "english": "en",
    "pidgin": None,   # no token exists
    "igbo": None,     # no token exists
}

TEL = next(c for c in CONDITIONS if c.name == "tel_8k_g711")


def normalize(text: str) -> str:
    """Lowercase, drop punctuation, collapse spaces. The simple normaliser."""
    text = text.lower().strip()
    text = re.sub(r"[.,!?;:\"'’‘“”\-—–()\[\]{}/\\]", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def wer(ref: str, hyp: str) -> float:
    return jiwer.wer(normalize(ref), normalize(hyp))


def load_pairs(clips: Path, gold: Path):
    """Match every wav to its txt by shared stem. Warn on anything unmatched."""
    pairs = []
    for wav in sorted(clips.glob("*.wav")):
        txt = gold / f"{wav.stem}.txt"
        if not txt.exists():
            print(f"  (skipping {wav.name}: no matching {wav.stem}.txt)")
            continue
        reference = txt.read_text(encoding="utf-8").strip()
        if reference:
            pairs.append((wav, reference))
    return pairs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--lang", required=True,
                    help="pidgin, igbo, swahili, yoruba, hausa, english")
    ap.add_argument("--clips", default="data/clips")
    ap.add_argument("--gold", default="data/gold")
    ap.add_argument("--work", default="data/_telephony",
                    help="scratch folder for the phone-line versions")
    args = ap.parse_args()

    lang = args.lang.lower()
    if lang not in WHISPER_CODE:
        print(f"Unknown language '{lang}'. Known: {', '.join(sorted(WHISPER_CODE))}")
        sys.exit(1)

    code = WHISPER_CODE[lang]
    routed = code is None
    if routed:
        print(f"\n  NOTE: Whisper has no code for {lang}. Routing to English.")
        print("  That routing is itself the finding. Watch what it does.\n")
        code = "en"

    pairs = load_pairs(Path(args.clips), Path(args.gold))
    if not pairs:
        print("\nNo clip/transcript pairs found.")
        print("Did you create data/clips/*.wav and data/gold/*.txt with matching names?")
        sys.exit(1)

    print(f"Found {len(pairs)} clips. Loading whisper-small (one-time ~460 MB)...")
    from transformers import pipeline
    asr = pipeline("automatic-speech-recognition",
                   model="openai/whisper-small", chunk_length_s=30)

    def transcribe(path: str) -> str:
        out = asr(path, generate_kwargs={"language": code, "task": "transcribe"})
        return out["text"].strip()

    work = Path(args.work)
    work.mkdir(parents=True, exist_ok=True)

    clean_wers, phone_wers = [], []
    print("\n" + "=" * 70)
    print(f"{'clip':<10}{'clean 16k':>12}{'phone 8k':>12}{'penalty':>12}")
    print("-" * 70)

    for wav, reference in pairs:
        clean_hyp = transcribe(str(wav))
        tel_path = apply_condition(wav, work / f"{wav.stem}.wav", TEL)
        phone_hyp = transcribe(str(tel_path))

        w_clean = wer(reference, clean_hyp)
        w_phone = wer(reference, phone_hyp)
        clean_wers.append(w_clean)
        phone_wers.append(w_phone)

        print(f"{wav.stem:<10}{w_clean:>11.1%}{w_phone:>11.1%}"
              f"{(w_phone - w_clean) * 100:>+11.1f}")

    mc = sum(clean_wers) / len(clean_wers)
    mp = sum(phone_wers) / len(phone_wers)

    print("-" * 70)
    print(f"{'MEAN':<10}{mc:>11.1%}{mp:>11.1%}{(mp - mc) * 100:>+11.1f}")
    print("=" * 70)
    print(f"\nWhisper-small on {lang}:")
    print(f"  Clean studio audio:  {mc:.1%} word error rate")
    print(f"  Down a phone line:   {mp:.1%} word error rate")
    print(f"  The phone line cost  {(mp - mc) * 100:+.1f} percentage points.\n")
    if routed:
        print("  Remember: this language has no Whisper token. Every number above")
        print("  is what happens when the industry's default model meets a language")
        print("  it was never taught. That sentence is your paper's first line.\n")
    print("This is a number nobody has published. Write it down. Screenshot it.\n")


if __name__ == "__main__":
    main()
