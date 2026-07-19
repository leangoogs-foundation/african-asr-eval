"""
run_benchmark.py — produce the main results for Paper 2.

    python run_benchmark.py --manifest ../data/manifest_expanded.csv --out ../results

Section 4.2 (the 8kHz penalty) is the paper. Everything else is support.

License: MIT
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd

from systems import SYSTEMS, Unsupported, coverage_table
from scoring import score_all


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--manifest", required=True,
                    help="expanded manifest from telephony.build_conditions()")
    ap.add_argument("--out", default="../results")
    ap.add_argument("--limit", type=int, default=None,
                    help="cap clips per language for a smoke test")
    args = ap.parse_args()

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    # ------------------------------------------------------------------
    # Publish this before running anything. For some languages the answer
    # is that no vendor supports them at all.
    # ------------------------------------------------------------------
    cov = pd.DataFrame(coverage_table())
    cov.to_csv(out / "language_coverage.csv", index=False)
    print("\nLANGUAGE COVERAGE — who even offers these languages")
    print(cov.to_string(index=False))
    print()

    df = pd.read_csv(args.manifest)
    if args.limit:
        df = df.groupby(["language", "condition"]).head(args.limit)

    rows = []
    unsupported = []

    for _, clip in df.iterrows():
        for sys in SYSTEMS:
            try:
                hyp = sys.transcribe(clip["rendered_path"], clip["language"])
            except Unsupported as e:
                unsupported.append({"system": sys.name,
                                    "language": clip["language"],
                                    "reason": str(e)})
                continue
            except Exception as e:
                print(f"  ERR {sys.name} {clip['clip_id']}: {str(e)[:70]}")
                continue

            for s in score_all(clip["gold_text"], hyp):
                rows.append({
                    "clip_id": clip["clip_id"],
                    "language": clip["language"],
                    "system": sys.name,
                    "system_kind": sys.kind,
                    "audio_condition": clip["condition"],
                    "sample_rate": clip["sample_rate"],
                    "codec": clip["codec"],
                    "snr_bucket": clip["snr_bucket"],
                    "code_switch": clip.get("code_switch", "unknown"),
                    "speaker_gender": clip.get("speaker_gender", "unknown"),
                    "accent_region": clip.get("accent_region", "unknown"),
                    "norm_condition": s.condition,
                    "diacritics": s.diacritics,
                    "wer": s.wer,
                    "cer": s.cer,
                    "sub": s.sub, "del": s.dele, "ins": s.ins,
                    "n_words": s.n_words,
                    "hyp": hyp,
                })

    res = pd.DataFrame(rows)
    res.to_csv(out / "raw_results.csv", index=False)

    if unsupported:
        u = pd.DataFrame(unsupported).drop_duplicates()
        u.to_csv(out / "unsupported.csv", index=False)

    # ------------------------------------------------------------------
    # SECTION 4.2 — THE MONEY TABLE
    # Same clips. Two sample rates. One variable.
    # ------------------------------------------------------------------
    main_slice = res[(res.norm_condition == "standard") &
                     (res.diacritics == "kept")]

    penalty = main_slice.pivot_table(
        index=["system", "language"],
        columns="audio_condition",
        values="wer",
        aggfunc="mean")

    if "orig_16k" in penalty.columns and "tel_8k_g711" in penalty.columns:
        penalty["absolute_penalty"] = (penalty["tel_8k_g711"]
                                       - penalty["orig_16k"])
        penalty["relative_penalty_x"] = (penalty["tel_8k_g711"]
                                         / penalty["orig_16k"])

    penalty.to_csv(out / "SECTION_4_2_telephony_penalty.csv")

    print("\n" + "=" * 78)
    print("SECTION 4.2 — THE 8kHz PENALTY (same clips, standard norm)")
    print("This table is the paper.")
    print("=" * 78)
    print(penalty.round(3).to_string())

    # ------------------------------------------------------------------
    # SECTION 4.3 — the code-switch cliff
    # ------------------------------------------------------------------
    cs = main_slice[main_slice.audio_condition == "tel_8k_g711"]
    cliff = cs.pivot_table(index=["system", "language"],
                           columns="code_switch", values="wer",
                           aggfunc="mean")
    cliff.to_csv(out / "SECTION_4_3_codeswitch_cliff.csv")
    print("\n" + "=" * 78)
    print("SECTION 4.3 — THE CODE-SWITCH CLIFF (8kHz+G.711)")
    print("=" * 78)
    print(cliff.round(3).to_string())

    # ------------------------------------------------------------------
    # SECTION 4.5 — the WER/CER gap
    # "The model hears you, it just cannot spell you."
    # ------------------------------------------------------------------
    gap = (main_slice.groupby(["system", "language"])[["wer", "cer"]]
           .mean().round(3))
    gap["gap"] = (gap.wer - gap.cer).round(3)
    gap["wer_over_cer"] = (gap.wer / gap.cer).round(2)
    gap.to_csv(out / "SECTION_4_5_wer_cer_gap.csv")
    print("\n" + "=" * 78)
    print("SECTION 4.5 — WER vs CER (morphology penalty)")
    print("=" * 78)
    print(gap.to_string())

    # ------------------------------------------------------------------
    # SECTION 4.6 — the diacritic penalty
    # ------------------------------------------------------------------
    dia = res[res.norm_condition == "standard"].pivot_table(
        index=["system", "language"], columns="diacritics",
        values="wer", aggfunc="mean")
    dia.to_csv(out / "SECTION_4_6_diacritic_penalty.csv")

    # ------------------------------------------------------------------
    # Normalization spread — the honesty check
    # ------------------------------------------------------------------
    spread = res[res.diacritics == "kept"].pivot_table(
        index=["system", "language"], columns="norm_condition",
        values="wer", aggfunc="mean")
    spread["strict_minus_lenient"] = (spread.get("strict", 0)
                                      - spread.get("lenient", 0))
    spread.to_csv(out / "normalization_spread.csv")
    print("\n" + "=" * 78)
    print("NORMALIZATION SPREAD — how much of any WER claim is a choice")
    print("=" * 78)
    print(spread.round(3).to_string())

    print(f"\nAll results -> {out.resolve()}")


if __name__ == "__main__":
    main()
