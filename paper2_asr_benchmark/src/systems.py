"""
systems.py — uniform interface over every ASR system under audit.

Each system exposes: transcribe(path, lang_code) -> str

Language code mapping is a real source of error and a real finding.
Some systems have no code for Igbo at all. When a vendor has no code for a
language, that IS the result — record it as `unsupported`, do not silently
fall back to English. "Deepgram does not offer Igbo" belongs in the abstract.

License: MIT
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Callable

import requests
from dotenv import load_dotenv

load_dotenv()


class Unsupported(Exception):
    """The vendor does not offer this language. This is a result, not a bug."""


@dataclass
class System:
    name: str
    kind: str                       # open | api
    transcribe: Callable[[str, str], str]
    langs: dict                     # our lang name -> vendor code


# ---------------------------------------------------------------------------
# Whisper (open, self-hosted)
# ---------------------------------------------------------------------------

_whisper_cache = {}

WHISPER_LANGS = {
    "swahili": "sw", "yoruba": "yo", "hausa": "ha",
    "pidgin": "en",       # no Pidgin code exists. Document this choice loudly.
    "igbo": None,         # Whisper has NO Igbo. This is a headline finding.
    "english": "en",
}


def _whisper(model_size: str):
    def fn(path: str, lang: str) -> str:
        import whisper
        code = WHISPER_LANGS.get(lang)
        if code is None:
            raise Unsupported(f"whisper has no language code for {lang}")
        if model_size not in _whisper_cache:
            _whisper_cache[model_size] = whisper.load_model(model_size)
        m = _whisper_cache[model_size]
        return m.transcribe(path, language=code, fp16=False)["text"]
    return fn


# ---------------------------------------------------------------------------
# Deepgram
# ---------------------------------------------------------------------------

DEEPGRAM_LANGS = {
    "swahili": "sw", "english": "en",
    "yoruba": None, "hausa": None, "igbo": None, "pidgin": None,
}


def _deepgram(path: str, lang: str) -> str:
    code = DEEPGRAM_LANGS.get(lang)
    if code is None:
        raise Unsupported(f"deepgram does not support {lang}")
    key = os.getenv("DEEPGRAM_API_KEY")
    with open(path, "rb") as f:
        r = requests.post(
            f"https://api.deepgram.com/v1/listen?model=nova-2&language={code}",
            headers={"Authorization": f"Token {key}",
                     "Content-Type": "audio/wav"},
            data=f, timeout=120)
    r.raise_for_status()
    return r.json()["results"]["channels"][0]["alternatives"][0]["transcript"]


# ---------------------------------------------------------------------------
# MMS (Meta) — claims 1000+ languages. Test the claim.
# ---------------------------------------------------------------------------

MMS_LANGS = {
    "swahili": "swh", "yoruba": "yor", "hausa": "hau",
    "igbo": "ibo", "pidgin": "pcm", "english": "eng",
}

_mms_cache = {}


def _mms(path: str, lang: str) -> str:
    from transformers import Wav2Vec2ForCTC, AutoProcessor
    import torchaudio, torch

    code = MMS_LANGS.get(lang)
    if code is None:
        raise Unsupported(f"mms has no code for {lang}")

    if "m" not in _mms_cache:
        _mms_cache["p"] = AutoProcessor.from_pretrained("facebook/mms-1b-all")
        _mms_cache["m"] = Wav2Vec2ForCTC.from_pretrained("facebook/mms-1b-all")

    proc, model = _mms_cache["p"], _mms_cache["m"]
    proc.tokenizer.set_target_lang(code)
    model.load_adapter(code)

    wav, sr = torchaudio.load(path)
    if sr != 16_000:
        wav = torchaudio.functional.resample(wav, sr, 16_000)
    inputs = proc(wav.squeeze().numpy(), sampling_rate=16_000,
                  return_tensors="pt")
    with torch.no_grad():
        logits = model(**inputs).logits
    ids = torch.argmax(logits, dim=-1)[0]
    return proc.decode(ids)


# ---------------------------------------------------------------------------
# Registry
# ---------------------------------------------------------------------------

SYSTEMS = [
    System("whisper-large-v3", "open", _whisper("large-v3"), WHISPER_LANGS),
    System("whisper-large-v3-turbo", "open", _whisper("turbo"), WHISPER_LANGS),
    System("deepgram-nova-2", "api", _deepgram, DEEPGRAM_LANGS),
    System("mms-1b-all", "open", _mms, MMS_LANGS),
    # Add: AWS Transcribe, Google Chirp, Azure Speech, SeamlessM4T v2
    # Add your Conformer here when it exists. Paper 2 ships without it.
]


def coverage_table() -> list[dict]:
    """
    Which vendor supports which language, at all.

    Run this FIRST. It is a table you can publish before running a single
    clip, and for several of your languages the answer is 'nobody'.
    That table alone is a LinkedIn post.
    """
    langs = ["english", "swahili", "hausa", "yoruba", "igbo", "pidgin"]
    rows = []
    for s in SYSTEMS:
        row = {"system": s.name, "kind": s.kind}
        for l in langs:
            row[l] = s.langs.get(l) or "UNSUPPORTED"
        rows.append(row)
    return rows
