"""
normalize.py — text normalization for WER, in three documented conditions.

This file is the paper's defence. Every WER number depends on normalization
choices, and vendors exploit that to report flattering numbers. Publishing
the normalizer as code, and reporting all three conditions, is what makes
this an audit rather than an opinion.

When a vendor disputes a number, you send them this file.

License: MIT
"""

from __future__ import annotations

import re
import unicodedata

# ---------------------------------------------------------------------------
# Condition 1: STRICT — lowercase + punctuation only
# ---------------------------------------------------------------------------

_PUNCT = re.compile(r"[.,!?;:\"'’‘“”\-—–()\[\]{}/\\]")
_WS = re.compile(r"\s+")


def strict(text: str) -> str:
    """Minimum intervention. Diacritics preserved."""
    text = unicodedata.normalize("NFC", text)
    text = text.lower()
    text = _PUNCT.sub(" ", text)
    text = _WS.sub(" ", text)
    return text.strip()


# ---------------------------------------------------------------------------
# Condition 2: STANDARD — strict + number normalization
# ---------------------------------------------------------------------------

_NUM_EN = {
    "0": "zero", "1": "one", "2": "two", "3": "three", "4": "four",
    "5": "five", "6": "six", "7": "seven", "8": "eight", "9": "nine",
    "10": "ten", "11": "eleven", "12": "twelve", "13": "thirteen",
    "14": "fourteen", "15": "fifteen", "16": "sixteen", "17": "seventeen",
    "18": "eighteen", "19": "nineteen", "20": "twenty", "30": "thirty",
    "40": "forty", "50": "fifty", "60": "sixty", "70": "seventy",
    "80": "eighty", "90": "ninety", "100": "hundred", "1000": "thousand",
}

# Currency: the single most common failure in fintech call audio.
# "N5000" / "₦5,000" / "5k" / "five thousand naira" all mean one thing.
_CURRENCY = re.compile(r"[₦$€£]\s?([\d,]+)")


def _expand_digits(token: str) -> str:
    """Spell out digit strings digit-by-digit. Documented, crude, consistent."""
    if token in _NUM_EN:
        return _NUM_EN[token]
    if token.isdigit():
        return " ".join(_NUM_EN.get(c, c) for c in token)
    return token


def standard(text: str) -> str:
    text = _CURRENCY.sub(r"\1 naira", text)     # ₦5,000 -> 5000 naira
    text = text.replace(",", "")                 # 5,000 -> 5000
    text = strict(text)
    text = " ".join(_expand_digits(t) for t in text.split())
    return _WS.sub(" ", text).strip()


# ---------------------------------------------------------------------------
# Condition 3: LENIENT — standard + orthographic variant mapping
# ---------------------------------------------------------------------------
#
# Nigerian Pidgin has no standardised orthography. Two native speakers will
# spell the same utterance differently. Counting that as a machine error is
# dishonest. But mapping variants is a judgement call, so it gets its own
# condition and every rule is listed here in the open.
#
# The SPREAD between standard and lenient is itself a finding: it measures
# orthographic instability. Report it.

_PIDGIN_VARIANTS = {
    "abeg": "abeg", "biko": "abeg",
    "dey": "dey", "de": "dey", "they": "dey",
    "wetin": "wetin", "wetin?": "wetin", "watin": "wetin",
    "na": "na", "naa": "na",
    "abi": "abi", "abii": "abi",
    "make": "make", "mek": "make",
    "wey": "wey", "we": "wey",
    "sabi": "sabi", "sabby": "sabi",
    "don": "don", "dun": "don",
    "go": "go", "goo": "go",
    "oga": "oga", "ogah": "oga",
    "small": "small", "smal": "small",
    "money": "money", "moni": "money",
    "una": "una", "unah": "una",
    "comot": "comot", "komot": "comot",
    "wan": "wan", "won": "wan",
    "no": "no", "noo": "no",
}

_SWAHILI_VARIANTS = {
    # Sheng / standard Swahili spelling drift
    "sasa": "sasa", "saa": "sasa",
    "pesa": "pesa", "pesah": "pesa",
    "ndio": "ndio", "ndiyo": "ndio",
    "sawa": "sawa", "sawasawa": "sawa",
    "hapana": "hapana", "apana": "hapana",
}

_VARIANTS = {**_PIDGIN_VARIANTS, **_SWAHILI_VARIANTS}


def lenient(text: str) -> str:
    text = standard(text)
    return " ".join(_VARIANTS.get(t, t) for t in text.split())


# ---------------------------------------------------------------------------
# Diacritic handling — its own axis, not part of the conditions
# ---------------------------------------------------------------------------

def strip_diacritics(text: str) -> str:
    """
    Used for the diacritic-penalty experiment, NOT applied by default.

    Default is diacritics-preserved, because stripping them silently is
    exactly the practice that made every model tone-deaf to Igbo and Yoruba
    in the first place. If you strip by default, you launder the vendor's
    failure into a better-looking number.
    """
    d = unicodedata.normalize("NFD", text)
    s = "".join(c for c in d if unicodedata.category(c) != "Mn")
    return unicodedata.normalize("NFC", s)


CONDITIONS = {
    "strict": strict,
    "standard": standard,
    "lenient": lenient,
}
