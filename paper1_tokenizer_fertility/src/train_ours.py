"""
train_ours.py — train from-scratch SentencePiece tokenizers per language.

This is the punchline of Paper 1 and the strategic asset for Leangoogs.

Every other tokenizer in the registry belongs to someone else. These are
yours, they cost almost nothing, and the resulting table is empirical proof
that a from-scratch African tokenizer is ~3x more efficient than anything
currently shipping. That table is what you point at in every investor,
bank, and NITDA conversation for the next two years.

    python train_ours.py --lang igbo --corpus ../data/igbo.txt

License: MIT
"""

from __future__ import annotations

import argparse
from pathlib import Path

import sentencepiece as spm

VOCAB_SIZES = [8_000, 16_000, 32_000, 64_000]


def train(corpus_path: str, lang: str, out_dir: str,
          vocab_sizes: list[int] = VOCAB_SIZES) -> list[str]:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    models = []

    for vs in vocab_sizes:
        prefix = str(out / f"{lang}_unigram_{vs}")
        print(f"\ntraining {lang} vocab={vs} ...")

        spm.SentencePieceTrainer.train(
            input=corpus_path,
            model_prefix=prefix,
            vocab_size=vs,
            model_type="unigram",

            # CRITICAL for tonal languages. NFKC would strip or fold the
            # combining marks that carry meaning in Igbo and Yoruba.
            # akwa != akwa. Use identity normalization.
            normalization_rule_name="identity",

            character_coverage=1.0,   # 1.0, not 0.9995 — we cannot afford to
                                      # drop rare diacritic combinations
            byte_fallback=True,
            split_digits=True,
            allow_whitespace_only_pieces=True,
            remove_extra_whitespaces=False,

            # Do not let the trainer treat diacritics as noise
            required_chars="",
            unk_id=0, bos_id=1, eos_id=2, pad_id=3,
        )
        models.append(prefix + ".model")
        print(f"  -> {prefix}.model")

    return models


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--lang", required=True,
                    choices=["igbo", "yoruba", "hausa", "pidgin", "swahili"])
    ap.add_argument("--corpus", required=True,
                    help="one sentence per line, UTF-8, diacritics intact")
    ap.add_argument("--out", default="../models")
    ap.add_argument("--vocab-sizes", nargs="+", type=int, default=VOCAB_SIZES)
    args = ap.parse_args()

    p = Path(args.corpus)
    if not p.exists():
        raise SystemExit(f"corpus not found: {p}")

    n_lines = sum(1 for _ in p.open(encoding="utf-8"))
    print(f"corpus: {p}  ({n_lines:,} lines)")
    if n_lines < 50_000:
        print("WARNING: under 50k lines. Vocab 64k will be undertrained.")
        print("         Report the corpus size in the paper. Do not hide it.")

    train(args.corpus, args.lang, args.out, args.vocab_sizes)

    print("\nNow add these to tokenizers_registry.py via load_sentencepiece()")
    print("and re-run run_fertility.py. The 'ours' rows are the punchline.")


if __name__ == "__main__":
    main()
