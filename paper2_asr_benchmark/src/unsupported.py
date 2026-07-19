"""
unsupported.py — measuring what happens to a language the model has no token for.

THE PROBLEM WITH THE OBVIOUS EXPERIMENT
---------------------------------------
"Whisper scores 98% WER on Igbo" is not a result. Whisper has no Igbo token.
Everyone predicts it. A reviewer will ask why you bothered, and they will be
right.

The publishable questions are the ones practitioners actually face:

  Q1. Igbo has no Whisper token. Practitioners force *some* code anyway.
      Which wrong code is least wrong? Nobody has published this.

  Q2. When a model has no token for a language, does it fail loudly or
      hallucinate fluently? Fluent failure is a deployment safety problem,
      not an accuracy problem, and QA teams cannot see it.

  Q3. MMS *does* support Igbo — via an adapter trained on ~32h of one person
      reading the New Testament in a studio. What does that do on 8kHz
      conversational telephony? This is the widest domain gap in speech AI
      and it is unmeasured.

  Q4. Does having a language token protect you from the 8kHz cliff, or does
      everything collapse equally? If supported languages lose 15pp and
      unsupported ones lose 40pp, exclusion compounds and that is the paper.

License: MIT
"""

from __future__ import annotations

import re
from dataclasses import dataclass, asdict

import jiwer


# ---------------------------------------------------------------------------
# Q1: the least-wrong-code sweep
# ---------------------------------------------------------------------------

# Igbo is Niger-Congo (Volta-Niger). Yorùbá is its closest relative with a
# Whisper token. Hausa is Afro-Asiatic and unrelated but West African and
# shares loan vocabulary. Swahili is Niger-Congo but Bantu, far from Igbo.
# English is what everyone actually forces, because it is the default.
#
# The hypothesis to beat: `yo` outperforms `en` on Igbo because of shared
# phonotactics. If that is true it is a free, actionable finding — every
# practitioner deploying Igbo today is using the wrong flag.
#
# It may well be false. Whisper's `yo` is itself thinly trained. Publish
# either way; a negative result here is still the first measurement.

IGBO_CANDIDATE_CODES = ["en", "yo", "ha", "sw", None]   # None = let Whisper autodetect
PIDGIN_CANDIDATE_CODES = ["en", "yo", "ha", None]

# Pidgin is English-lexified, so `en` should produce partially correct output
# rather than noise. That makes Pidgin the language where the numbers carry
# real information and real variance. Igbo is where they collapse. Report both:
# the contrast IS the finding.


# ---------------------------------------------------------------------------
# Q2: hallucination instrumentation
# ---------------------------------------------------------------------------

@dataclass
class Pathology:
    """Failure modes that a bare WER number hides completely."""
    wer: float
    wer_capped: float          # min(wer, 1.0) — see note below
    insertion_rate: float      # insertions / reference words
    length_ratio: float        # hyp words / ref words
    is_hallucinating: bool     # fluent invention, not recognition
    is_empty: bool             # gave up entirely
    is_looping: bool           # Whisper's repetition failure mode
    verdict: str


def detect_loop(text: str, min_reps: int = 3) -> bool:
    """
    Whisper's signature failure: it locks onto an n-gram and repeats it until
    the token budget runs out. Common on out-of-distribution audio, which is
    exactly our condition.
    """
    words = text.lower().split()
    if len(words) < min_reps * 2:
        return False
    for n in (1, 2, 3, 4):
        for i in range(len(words) - n * min_reps + 1):
            gram = words[i:i + n]
            if all(words[i + k * n:i + (k + 1) * n] == gram for k in range(min_reps)):
                return True
    return False


def analyse(reference: str, hypothesis: str) -> Pathology:
    """
    Score, and then say *how* it failed.

    On WER > 100%: this is not a bug. WER = (S + D + I) / N, and I is unbounded
    because the model can invent arbitrarily many words. A model that outputs
    three sentences of confident English for four Igbo words scores well over
    100%.

    We report BOTH raw and capped. Capping is what most papers do silently, and
    it destroys precisely the signal we care about: capped WER cannot tell the
    difference between "transcribed nothing" and "invented a paragraph". Those
    are opposite failures with opposite consequences. Document the choice; do
    not let the metric hide it.
    """
    ref_words = reference.lower().split()
    hyp_words = hypothesis.lower().split()
    n = len(ref_words)

    if n == 0:
        raise ValueError("empty reference — drop this clip from the manifest")

    out = jiwer.process_words(" ".join(ref_words), " ".join(hyp_words))
    ins_rate = out.insertions / n
    len_ratio = len(hyp_words) / n

    is_empty = len(hyp_words) == 0
    is_looping = detect_loop(hypothesis)

    # Hallucination: produced substantially MORE text than was said, and nearly
    # all of it wrong. Fluent invention, not partial recognition.
    is_hallucinating = (
        len_ratio > 1.5
        and out.wer > 0.8
        and not is_looping
        and not is_empty
    )

    if is_empty:
        verdict = "SILENT — produced nothing"
    elif is_looping:
        verdict = "LOOPING — locked into repetition"
    elif is_hallucinating:
        verdict = "HALLUCINATING — fluent, confident, unrelated to the audio"
    elif out.wer > 0.8:
        verdict = "FAILED — output unusable"
    elif out.wer > 0.35:
        verdict = "DEGRADED — needs heavy human correction"
    elif out.wer > 0.15:
        verdict = "USABLE"
    else:
        verdict = "GOOD"

    return Pathology(
        wer=out.wer,
        wer_capped=min(out.wer, 1.0),
        insertion_rate=ins_rate,
        length_ratio=len_ratio,
        is_hallucinating=is_hallucinating,
        is_empty=is_empty,
        is_looping=is_looping,
        verdict=verdict,
    )


# ---------------------------------------------------------------------------
# Q3: MMS — the Bible problem
# ---------------------------------------------------------------------------

MMS_NOTE = """
MMS-1B-all supports Igbo. Read how before you interpret the number.

Meta needed labelled audio for 1,100+ languages. No such corpus existed, so
they used the one text translated into nearly every language on earth: the New
Testament. The MMS-lab dataset is readings of the New Testament, averaging
~32 hours per language, recorded single-speaker.

So the Igbo adapter's entire world is:
  - one voice
  - reading, not speaking
  - scripture register, not market or call-centre register
  - studio conditions
  - no code-switching
  - no interruption, no overlap, no false starts

Now hand it a two-speaker code-switched 8kHz phone call about a bank transfer.

Every axis is out of distribution simultaneously. This is not a criticism of
MMS, which is a remarkable piece of work and is why Igbo has any coverage at
all. It is a measurement of what "supported" means in practice, and the answer
matters to anyone deploying it.

Nobody has published that measurement.
"""

MMS_LANGS = {
    "igbo": "ibo",
    "yoruba": "yor",
    "hausa": "hau",
    "swahili": "swh",
    # Nigerian Pidgin: MMS uses ISO 639-3 `pcm`. VERIFY before claiming either
    # way — check the shipped adapter list, do not trust this comment.
    "pidgin": "pcm",
}


def load_mms():
    """
    MMS via transformers. Adapters are loaded per language at runtime.

        model.load_adapter("ibo")
        processor.tokenizer.set_target_lang("ibo")

    First call downloads ~4GB. Do this on the box, not in the Space.
    """
    from transformers import Wav2Vec2ForCTC, AutoProcessor

    model_id = "facebook/mms-1b-all"
    processor = AutoProcessor.from_pretrained(model_id)
    model = Wav2Vec2ForCTC.from_pretrained(model_id)
    return model, processor


def mms_transcribe(model, processor, audio_16k, lang_code: str) -> str:
    import torch

    processor.tokenizer.set_target_lang(lang_code)
    model.load_adapter(lang_code)

    inputs = processor(audio_16k, sampling_rate=16_000, return_tensors="pt")
    with torch.no_grad():
        logits = model(**inputs).logits
    ids = torch.argmax(logits, dim=-1)[0]
    return processor.decode(ids)


# ---------------------------------------------------------------------------
# The result table
# ---------------------------------------------------------------------------

RESULT_SCHEMA = [
    "clip_id", "language", "system", "forced_lang_code",
    "condition",            # clean_16k | telephony_8k_g711
    "code_switch_density",  # none | light | heavy
    "wer", "wer_capped", "cer",
    "insertion_rate", "length_ratio", "verdict",
    "hypothesis",
]

HEADLINE_TABLES = """
Table 1 — Coverage. Which system has a token for which language.
          Needs zero clips. Publishable today.

Table 2 — The least-wrong code. Igbo and Pidgin WER across every forced code.
          Answers a question every practitioner faces and nobody has answered.

Table 3 — The telephony delta. Same clips, 16kHz vs 8kHz+G.711, per system,
          per language. THIS IS THE PAPER.

Table 4 — Failure mode distribution. What fraction of outputs are silent vs
          looping vs hallucinating. The safety finding. Never reported anywhere.

Table 5 — MMS on Igbo, by domain distance. Bible-trained adapter meets
          conversational telephony. The quotable one.
"""


if __name__ == "__main__":
    print(__doc__)
    print(MMS_NOTE)
    print(HEADLINE_TABLES)

    # Smoke test the pathology detector on synthetic cases.
    cases = [
        ("nnọọ kedu ka ị mere", "nnọọ kedu ka ị mere", "perfect"),
        ("nnọọ kedu ka ị mere", "", "silent"),
        ("nnọọ kedu ka ị mere", "the the the the the the the the", "looping"),
        ("nnọọ kedu ka ị mere",
         "and so I was thinking about the weather in London today which is quite nice",
         "hallucinating"),
        ("abeg send the money give am now", "beg send money give them now", "pidgin-realistic"),
    ]

    print("=" * 72)
    print("Pathology detector — smoke test")
    print("=" * 72)
    for ref, hyp, label in cases:
        p = analyse(ref, hyp)
        print(f"\n[{label}]")
        print(f"  ref: {ref!r}")
        print(f"  hyp: {hyp!r}")
        print(f"  WER {p.wer:6.1%}  capped {p.wer_capped:6.1%}  "
              f"len_ratio {p.length_ratio:.2f}")
        print(f"  -> {p.verdict}")
