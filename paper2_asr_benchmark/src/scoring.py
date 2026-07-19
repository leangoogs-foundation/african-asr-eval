"""
scoring.py — WER, CER, and inter-annotator agreement.

Includes a from-scratch Levenshtein implementation alongside the jiwer
call. You do not need both. You need the from-scratch one because when a
customer or a vendor disputes your number, you must be able to walk them
through the alignment grid cell by cell. That is the difference between
an auditor and someone running a script.

License: MIT
"""

from __future__ import annotations

from dataclasses import dataclass, asdict

import jiwer

from normalize import CONDITIONS, strip_diacritics


# ---------------------------------------------------------------------------
# The grid, by hand. Own the number you are selling.
# ---------------------------------------------------------------------------

def levenshtein_grid(ref: list[str], hyp: list[str]) -> list[list[int]]:
    """
    D[i][j] = min edits to turn ref[:i] into hyp[:j].

    Row 0 and column 0 are free: turning nothing into j words costs j
    insertions; turning i words into nothing costs i deletions.
    """
    n, m = len(ref), len(hyp)
    D = [[0] * (m + 1) for _ in range(n + 1)]

    for i in range(n + 1):
        D[i][0] = i
    for j in range(m + 1):
        D[0][j] = j

    for i in range(1, n + 1):
        for j in range(1, m + 1):
            cost = 0 if ref[i - 1] == hyp[j - 1] else 1
            D[i][j] = min(
                D[i - 1][j - 1] + cost,   # match or substitute  (diagonal)
                D[i - 1][j] + 1,          # delete a ref word    (from above)
                D[i][j - 1] + 1,          # insert a hyp word    (from left)
            )
    return D


def backtrace(ref: list[str], hyp: list[str], D: list[list[int]]) -> list[tuple]:
    """
    Walk the grid backwards to recover the actual alignment.

    This is what you show a customer who says "your number is wrong".
    Returns [(op, ref_word, hyp_word), ...] where op is one of
    equal | sub | del | ins.
    """
    i, j = len(ref), len(hyp)
    ops = []
    while i > 0 or j > 0:
        if i > 0 and j > 0:
            cost = 0 if ref[i - 1] == hyp[j - 1] else 1
            if D[i][j] == D[i - 1][j - 1] + cost:
                ops.append(("equal" if cost == 0 else "sub",
                            ref[i - 1], hyp[j - 1]))
                i, j = i - 1, j - 1
                continue
        if i > 0 and D[i][j] == D[i - 1][j] + 1:
            ops.append(("del", ref[i - 1], None))
            i -= 1
            continue
        ops.append(("ins", None, hyp[j - 1]))
        j -= 1
    return list(reversed(ops))


def wer_from_scratch(ref_text: str, hyp_text: str) -> dict:
    """No library. Same answer as jiwer. Used to verify the harness."""
    ref, hyp = ref_text.split(), hyp_text.split()
    D = levenshtein_grid(ref, hyp)
    ops = backtrace(ref, hyp, D)

    S = sum(1 for o, _, _ in ops if o == "sub")
    Dl = sum(1 for o, _, _ in ops if o == "del")
    I = sum(1 for o, _, _ in ops if o == "ins")
    N = len(ref)

    return {"wer": (S + Dl + I) / N if N else 0.0,
            "sub": S, "del": Dl, "ins": I, "n_words": N,
            "edit_distance": D[len(ref)][len(hyp)], "alignment": ops}


# ---------------------------------------------------------------------------
# Production scoring
# ---------------------------------------------------------------------------

@dataclass
class Score:
    condition: str          # strict | standard | lenient
    diacritics: str         # kept | stripped
    wer: float
    cer: float
    sub: int
    dele: int
    ins: int
    n_words: int
    n_chars: int


def score_all(gold: str, hyp: str) -> list[Score]:
    """
    Score one (gold, hypothesis) pair under every normalization condition
    and both diacritic treatments. Six numbers per clip per system.

    The SPREAD across conditions is a finding, not noise. Report it.
    """
    out = []
    for dia_name, dia_fn in (("kept", lambda s: s),
                             ("stripped", strip_diacritics)):
        g0, h0 = dia_fn(gold), dia_fn(hyp)
        for cond_name, norm in CONDITIONS.items():
            g, h = norm(g0), norm(h0)
            if not g.strip():
                continue
            m = jiwer.process_words(g, h)
            out.append(Score(
                condition=cond_name,
                diacritics=dia_name,
                wer=round(m.wer, 4),
                cer=round(jiwer.cer(g, h), 4),
                sub=m.substitutions,
                dele=m.deletions,
                ins=m.insertions,
                n_words=len(g.split()),
                n_chars=len(g),
            ))
    return out


def inter_annotator_wer(a: str, b: str) -> float:
    """
    Agreement between two human annotators, scored as WER.

    Target: under 5%. If your two humans disagree more than that, your gold
    is junk and every number downstream is junk.

    Almost no published ASR benchmark reports this. Reporting it is free
    differentiation and it is the first thing a serious reviewer looks for.
    """
    from normalize import standard
    ga, gb = standard(a), standard(b)
    return round(jiwer.wer(ga, gb), 4) if ga.strip() else 0.0
