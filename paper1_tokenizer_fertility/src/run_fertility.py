"""
run_fertility.py — produce the main results table for Paper 1.

    python run_fertility.py --out ../results

Anchors on FLORES-200 because it is parallel: the same meaning in every
language. Fertility comparisons on non-parallel corpora are not comparable
and the paper says so explicitly.

License: MIT
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd

from fertility import (
    measure,
    strip_diacritics,
    tax_ratio,
    cost_per_million_words,
    effective_context_words,
)
from tokenizers_registry import build_registry


# FLORES-200 language codes. Anchor corpus: parallel, same content everywhere.
FLORES_LANGS = {
    "english":  "eng_Latn",
    "swahili":  "swh_Latn",
    "igbo":     "ibo_Latn",
    "yoruba":   "yor_Latn",
    "hausa":    "hau_Latn",
    "amharic":  "amh_Ethi",   # optional: non-Latin script contrast
    "zulu":     "zul_Latn",   # optional: Bantu control vs Swahili
}

# Nigerian Pidgin is not in FLORES-200. It comes from MasakhaNEWS.
# This asymmetry MUST be disclosed: Pidgin numbers are not
# content-matched to the others and belong in a separate table.
EXTRA_LANGS = {
    "pidgin": ("masakhanews", "pcm"),
}


def load_flores(lang_code: str, split: str = "devtest") -> list[str]:
    from datasets import load_dataset
    ds = load_dataset("facebook/flores", lang_code, split=split,
                      trust_remote_code=True)
    return [r["sentence"] for r in ds]


def load_masakhanews(lang_code: str, split: str = "test") -> list[str]:
    from datasets import load_dataset
    ds = load_dataset("masakhane/masakhanews", lang_code, split=split)
    return [r["text"] for r in ds]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="../results")
    ap.add_argument("--skip-optional", action="store_true",
                    help="drop amharic/zulu for a faster first run")
    args = ap.parse_args()

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    print("Loading tokenizers...")
    toks, failures = build_registry()
    print(f"\n{len(toks)} loaded, {len(failures)} failed\n")

    if failures:
        (out / "tokenizer_failures.json").write_text(
            json.dumps(failures, indent=2))
        print("Failures written to tokenizer_failures.json "
              "-> these go in the paper's limitations section\n")

    langs = dict(FLORES_LANGS)
    if args.skip_optional:
        langs.pop("amharic", None)
        langs.pop("zulu", None)

    # ------------------------------------------------------------------
    # Load corpora
    # ------------------------------------------------------------------
    corpora: dict[str, tuple[str, list[str]]] = {}

    for lang, code in langs.items():
        print(f"corpus: flores/{lang}")
        corpora[lang] = ("flores200_devtest", load_flores(code))

    for lang, (src, code) in EXTRA_LANGS.items():
        print(f"corpus: {src}/{lang}  (NOT content-matched to FLORES)")
        corpora[lang] = (f"{src}_test", load_masakhanews(code))

    # ------------------------------------------------------------------
    # The runs: every tokenizer x every language x {diacritized, stripped}
    # ------------------------------------------------------------------
    rows = []
    for tok in toks:
        for lang, (corpus_name, lines) in corpora.items():
            for condition in ("diacritized", "stripped"):
                text = lines if condition == "diacritized" else [
                    strip_diacritics(x) for x in lines
                ]
                try:
                    r = measure(
                        lines=text,
                        encode=tok.encode,
                        tokenizer_name=tok.name,
                        language=lang,
                        corpus=corpus_name,
                        condition=condition,
                        decode_piece=tok.decode_piece,
                    )
                    d = r.as_dict()
                    d["family"] = tok.family
                    d["vocab_size"] = tok.vocab_size
                    rows.append(d)
                    print(f"  {tok.name:42s} {lang:9s} {condition:12s} "
                          f"fert={r.fertility:.3f} split={r.split_word_rate:.2f}")
                except Exception as e:
                    print(f"  FAIL {tok.name} {lang} {condition}: {str(e)[:60]}")

    df = pd.DataFrame(rows)
    df.to_csv(out / "fertility_raw.csv", index=False)

    # ------------------------------------------------------------------
    # The tax table — the headline
    # ------------------------------------------------------------------
    tax_rows = []
    for cond in ("diacritized", "stripped"):
        sub = df[df.condition == cond]
        for tokname in sub.tokenizer.unique():
            t = sub[sub.tokenizer == tokname]
            eng = t[t.language == "english"]
            if eng.empty:
                continue
            base = float(eng.fertility.iloc[0])
            for _, r in t.iterrows():
                tax_rows.append({
                    "tokenizer": tokname,
                    "family": r["family"],
                    "condition": cond,
                    "language": r["language"],
                    "fertility": r["fertility"],
                    "tax_vs_english": tax_ratio(r["fertility"], base),
                    "split_word_rate": r["split_word_rate"],
                    "byte_fallback_rate": r["byte_fallback_rate"],
                    # Section 5: turn the linguistics into money
                    "usd_per_1m_words_at_$3": cost_per_million_words(
                        r["fertility"], 3.00),
                    "words_in_128k_context": effective_context_words(
                        128_000, r["fertility"]),
                })

    tax = pd.DataFrame(tax_rows)
    tax.to_csv(out / "tax_table.csv", index=False)

    print("\n" + "=" * 72)
    print("MAIN TABLE — fertility tax vs English (diacritized, FLORES-200)")
    print("=" * 72)
    pivot = (tax[(tax.condition == "diacritized") &
                 (tax.language != "pidgin")]
             .pivot_table(index="tokenizer", columns="language",
                          values="tax_vs_english"))
    print(pivot.round(2).to_string())

    print("\n" + "=" * 72)
    print("THE DIACRITIC PENALTY — fertility increase from writing correctly")
    print("=" * 72)
    dia = df[df.condition == "diacritized"].set_index(["tokenizer", "language"]).fertility
    strp = df[df.condition == "stripped"].set_index(["tokenizer", "language"]).fertility
    penalty = ((dia - strp) / strp * 100).rename("pct_increase").reset_index()
    print(penalty[penalty.language.isin(["yoruba", "igbo", "hausa"])]
          .pivot_table(index="tokenizer", columns="language",
                       values="pct_increase").round(1).to_string())

    print(f"\nWritten to {out.resolve()}")


if __name__ == "__main__":
    main()
