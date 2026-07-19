"""
telephony.py — turn clean benchmark audio into what a real phone call sounds like.

This module IS Section 4.2, the money result of the paper.

Every academic ASR benchmark (FLEURS, Common Voice) uses clean 16kHz read
speech. Every real African commercial voice deployment is 8kHz, codec-
compressed, noisy telephony. Nobody has published the delta on the SAME
clips.

Same audio, same reference transcript, one variable. That is the cleanest
experiment available to you and it costs nothing but ffmpeg.

License: MIT
"""

from __future__ import annotations

import subprocess
from dataclasses import dataclass
from pathlib import Path


@dataclass
class Condition:
    name: str
    sample_rate: int
    codec: str | None      # None | g711_ulaw | gsm | opus_narrow
    description: str


CONDITIONS = [
    Condition("orig_16k", 16_000, None,
              "Original benchmark audio. What vendors report on."),
    Condition("tel_8k", 8_000, None,
              "Downsampled to telephony rate. No codec."),
    Condition("tel_8k_g711", 8_000, "g711_ulaw",
              "8kHz + G.711 mu-law. The standard PSTN / most call centres."),
    Condition("tel_8k_gsm", 8_000, "gsm",
              "8kHz + GSM. Mobile networks. The harshest realistic case."),
    Condition("voip_opus", 16_000, "opus_narrow",
              "VoIP narrowband. Modern softphone stacks."),
]


def _run(cmd: list[str]) -> None:
    r = subprocess.run(cmd, capture_output=True)
    if r.returncode != 0:
        raise RuntimeError(f"ffmpeg failed: {r.stderr.decode()[:300]}")


def apply_condition(src: str | Path, dst: str | Path, cond: Condition) -> Path:
    """
    Render one clip under one condition.

    The codec round-trip matters. Downsampling to 8kHz throws away
    frequencies above 4kHz. Applying G.711 then quantises what's left to
    8 bits logarithmically. Applying GSM then throws away most of that
    again. Each step is a real thing that happens to a real call before
    it ever reaches your ASR, and each step is invisible in every published
    benchmark.
    """
    src, dst = Path(src), Path(dst)
    dst.parent.mkdir(parents=True, exist_ok=True)

    if cond.codec is None:
        _run(["ffmpeg", "-y", "-loglevel", "error",
              "-i", str(src),
              "-ar", str(cond.sample_rate), "-ac", "1",
              str(dst)])
        return dst

    tmp = dst.with_suffix(".tmp")

    if cond.codec == "g711_ulaw":
        # encode to mu-law, then decode back to PCM. The round-trip is the point.
        _run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(src),
              "-ar", "8000", "-ac", "1", "-acodec", "pcm_mulaw",
              "-f", "wav", str(tmp)])
        _run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(tmp),
              "-ar", "8000", "-ac", "1", "-acodec", "pcm_s16le", str(dst)])

    elif cond.codec == "gsm":
        _run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(src),
              "-ar", "8000", "-ac", "1", "-acodec", "libgsm",
              "-f", "gsm", str(tmp)])
        _run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(tmp),
              "-ar", "8000", "-ac", "1", "-acodec", "pcm_s16le", str(dst)])

    elif cond.codec == "opus_narrow":
        _run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(src),
              "-ac", "1", "-acodec", "libopus", "-b:a", "16k",
              "-application", "voip", "-f", "opus", str(tmp)])
        _run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(tmp),
              "-ar", "16000", "-ac", "1", "-acodec", "pcm_s16le", str(dst)])

    else:
        raise ValueError(f"unknown codec: {cond.codec}")

    tmp.unlink(missing_ok=True)
    return dst


def measure_snr(path: str | Path) -> float:
    """
    Rough SNR estimate for the noise stratification axis.

    Uses the 10th percentile frame energy as the noise floor. Crude, but
    it is consistent, it is documented, and it beats labelling clips
    'noisy' by vibes. State the method in the paper.
    """
    import numpy as np
    import soundfile as sf

    x, sr = sf.read(str(path))
    if x.ndim > 1:
        x = x.mean(axis=1)

    frame = int(0.025 * sr)
    hop = int(0.010 * sr)
    frames = [x[i:i + frame] for i in range(0, max(1, len(x) - frame), hop)]
    energies = np.array([float(np.sum(f ** 2)) + 1e-12 for f in frames])

    noise = float(np.percentile(energies, 10))
    signal = float(np.percentile(energies, 90))
    return round(10 * np.log10(signal / noise), 2)


def snr_bucket(snr_db: float) -> str:
    if snr_db >= 25:
        return "clean"
    if snr_db >= 15:
        return "moderate"
    return "noisy"


def build_conditions(manifest_csv: str, audio_root: str, out_root: str) -> str:
    """
    Render every clip under every condition. Returns path to expanded manifest.

    Input manifest columns: clip_id, path, gold_text, language, + tags
    Output adds: condition, rendered_path, snr_db, snr_bucket
    """
    import pandas as pd

    df = pd.read_csv(manifest_csv)
    rows = []

    for _, r in df.iterrows():
        src = Path(audio_root) / r["path"]
        for cond in CONDITIONS:
            dst = Path(out_root) / cond.name / f"{r['clip_id']}.wav"
            try:
                apply_condition(src, dst, cond)
                snr = measure_snr(dst)
                rows.append({
                    **r.to_dict(),
                    "condition": cond.name,
                    "sample_rate": cond.sample_rate,
                    "codec": cond.codec or "none",
                    "rendered_path": str(dst),
                    "snr_db": snr,
                    "snr_bucket": snr_bucket(snr),
                })
            except Exception as e:
                print(f"FAIL {r['clip_id']} {cond.name}: {str(e)[:80]}")

    out = Path(out_root) / "manifest_expanded.csv"
    pd.DataFrame(rows).to_csv(out, index=False)
    print(f"{len(rows)} clip-conditions -> {out}")
    return str(out)
