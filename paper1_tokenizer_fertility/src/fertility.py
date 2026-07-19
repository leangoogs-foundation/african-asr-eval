"""
fertility.py — core metrics for the tokenization tax paper.

Measures how many tokens each tokenizer spends per word, per language.
Everything here is deliberately simple. The contribution is the measurement,
not the method.

License: MIT
"""

from __future__ import annotations

import unicodedata
from dataclasses import dataclass, asdict
from typing import Callable, Iterable


# ---------------------------------------------------------------------------
# Text handling
# ---------------------------------------------------------------------------

def count_words(text: str) -> int:
    """
    Whitespace word count.

    Deliberately naive and documented as such in the paper. Any smarter
    definition (morpheme-aware, language-specific) would make cross-language
    comparison unfair, because the whole point is that a Swahili 'word'
    carries more meaning than an English one. Whitespace is the honest
    common denominator.
    """
    return len(text.split())


def count_bytes(text: str) -> int:
    """UTF-8 byte length. Tokenizer-agnostic size baseline."""
    return len(text.encode("utf-8"))


def strip_diacritics(text: str) -> str:
    """
    Remove combining marks. NFD decomposes, then we drop category Mn.

    Note: this removes Yoruba tone marks and Igbo tone marks, and it also
    handles the sub-dot on e-dot-below / o-dot-below because those decompose
    to base + U+0323. Hausa hooked letters (ɓ ɗ ƙ) are NOT decomposable and
    survive, which is correct — they are distinct letters, not diacritics.
    """
    decomposed = unicodedata.normalize("NFD", text)
    stripped = "".join(c for c in decomposed if unicodedata.category(c) != "Mn")
    return unicodedata.normalize("NFC", stripped)


def has_diacritics(text: str) -> bool:
    """True if the text contains any combining marks."""
    return any(
        unicodedata.category(c) == "Mn"
        for c in unicodedata.normalize("NFD", text)
    )


# ---------------------------------------------------------------------------
# The metric
# ---------------------------------------------------------------------------

@dataclass
class FertilityResult:
    tokenizer: str
    language: str
    condition: str          # "diacritized" | "stripped"
    corpus: str

    n_lines: int
    n_words: int
    n_bytes: int
    n_tokens: int

    fertility: float          # tokens / word
    bytes_per_token: float    # bytes / token
    chars_per_token: float
    split_word_rate: float    # fraction of words that became 2+ tokens
    byte_fallback_rate: float # fraction of tokens that are raw byte fallbacks

    def as_dict(self) -> dict:
        return asdict(self)


def _is_byte_fallback(piece: str) -> bool:
    """
    Detect byte-fallback tokens across tokenizer conventions.

    SentencePiece emits <0xC3>. HF BPE emits mojibake like 'Ã' / 'Ä'.
    tiktoken has no string pieces, so we handle that at the caller.
    """
    if piece.startswith("<0x") and piece.endswith(">"):
        return True
    # Latin-1 mojibake signature of a UTF-8 continuation byte
    if len(piece) == 1 and 0x80 <= ord(piece) <= 0xFF:
        return True
    return False


def measure(
    lines: Iterable[str],
    encode: Callable[[str], list],
    tokenizer_name: str,
    language: str,
    corpus: str,
    condition: str = "diacritized",
    decode_piece: Callable[[int], str] | None = None,
) -> FertilityResult:
    """
    Run a tokenizer over a corpus and produce one FertilityResult.

    Args:
        lines: iterable of text lines (one sentence each, ideally)
        encode: function mapping str -> list of token ids (or pieces)
        decode_piece: optional, maps a token id -> its string piece.
                      Needed for byte_fallback_rate. Pass None to skip.
    """
    n_lines = n_words = n_bytes = n_tokens = 0
    n_split_words = 0
    n_fallback = 0

    for line in lines:
        line = line.strip()
        if not line:
            continue

        n_lines += 1
        words = line.split()
        n_words += len(words)
        n_bytes += count_bytes(line)

        ids = encode(line)
        n_tokens += len(ids)

        # Per-word split rate: tokenize each word alone.
        # Slower, but it's the number that makes the finding legible
        # to non-specialists ("2 out of every 3 Igbo words get shredded").
        for w in words:
            if len(encode(w)) > 1:
                n_split_words += 1

        if decode_piece is not None:
            for tid in ids:
                try:
                    if _is_byte_fallback(decode_piece(tid)):
                        n_fallback += 1
                except Exception:
                    pass

    n_chars = sum(1 for _ in ())  # placeholder, recomputed below
    return FertilityResult(
        tokenizer=tokenizer_name,
        language=language,
        condition=condition,
        corpus=corpus,
        n_lines=n_lines,
        n_words=n_words,
        n_bytes=n_bytes,
        n_tokens=n_tokens,
        fertility=round(n_tokens / n_words, 4) if n_words else 0.0,
        bytes_per_token=round(n_bytes / n_tokens, 4) if n_tokens else 0.0,
        chars_per_token=0.0,  # filled by caller if wanted; bytes is the honest one
        split_word_rate=round(n_split_words / n_words, 4) if n_words else 0.0,
        byte_fallback_rate=round(n_fallback / n_tokens, 4) if n_tokens else 0.0,
    )


# ---------------------------------------------------------------------------
# Derived numbers — this is Section 5 of the paper
# ---------------------------------------------------------------------------

def tax_ratio(fertility_lang: float, fertility_english: float) -> float:
    """The headline number. How many times more expensive is this language."""
    return round(fertility_lang / fertility_english, 3)


def cost_per_million_words(fertility: float, usd_per_1m_tokens: float) -> float:
    """
    Convert fertility into money.

    This is the conversion almost nobody does, and it is why the paper
    travels beyond linguistics.
    """
    tokens = fertility * 1_000_000
    return round(tokens / 1_000_000 * usd_per_1m_tokens, 2)


def effective_context_words(context_window_tokens: int, fertility: float) -> int:
    """
    A 128k context window is not 128k for everyone.

    If Igbo fertility is 4.2, a 128k window holds ~30k Igbo words but
    ~98k English words. Same product, different amount of your language.
    """
    return int(context_window_tokens / fertility)
