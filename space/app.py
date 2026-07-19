"""
app.py — The Telephony Test.

A live demonstration of the thing nobody benchmarks: what happens to ASR
accuracy when audio arrives down a phone line instead of a studio microphone.

Every vendor reports accuracy on clean 16kHz audio. Almost every real
African-language deployment is 8kHz G.711 telephony. The gap between those
two numbers is not a footnote. For code-switched speech it is most of the
error, and no public benchmark measures it.

This Space measures it, live, on audio the visitor supplies.

Foundation-owned. MIT licensed.
"""

from __future__ import annotations

import numpy as np
import gradio as gr
import jiwer
import librosa

# ---------------------------------------------------------------------------
# Model. whisper-small runs on HF free CPU for short clips. Slow, honest.
# ---------------------------------------------------------------------------

MODEL_ID = "openai/whisper-small"
SR = 16_000  # Whisper's required input rate

_pipe = None


def get_pipe():
    """Lazy-load so the Space boots fast and only pays for the model on first use."""
    global _pipe
    if _pipe is None:
        from transformers import pipeline
        _pipe = pipeline(
            "automatic-speech-recognition",
            model=MODEL_ID,
            chunk_length_s=30,
        )
    return _pipe


# ---------------------------------------------------------------------------
# Language coverage. This table is a finding before a single clip is run.
# ---------------------------------------------------------------------------

# Whisper's language set is fixed at training time. A language either has a
# token or it does not. There is no Igbo token. There is no Pidgin token.
WHISPER_LANGS = {
    "Kiswahili": "sw",
    "Yorùbá": "yo",
    "Hausa": "ha",
    "Nigerian Pidgin": None,   # no code. Routed to English below.
    "Igbo": None,              # no code. At all.
    "English": "en",
}

COVERAGE_ROWS = [
    # language, speakers (M, approx), whisper, deepgram nova, google stt
    ["Kiswahili",       "~200",  "yes (sw)",  "yes",  "yes"],
    ["Hausa",           "~80",   "yes (ha)",  "no",   "yes"],
    ["Yorùbá",          "~45",   "yes (yo)",  "no",   "yes"],
    ["Igbo",            "~30",   "NO CODE",   "no",   "yes"],
    ["Nigerian Pidgin", "~120",  "NO CODE",   "no",   "no"],
]

COVERAGE_NOTE = """
**Read the Igbo and Pidgin rows.**

Roughly 150 million people speak Igbo or Nigerian Pidgin. Whisper, the most
widely deployed open speech model on earth, has no language token for either.
Not a poor one. None.

Nigerian Pidgin is routinely handled by routing it to the English decoder and
accepting whatever comes out. This benchmark reports that as a documented
choice rather than a silent fallback, because the fallback is itself the
finding.

*Coverage as recorded by this project. Vendors change support without notice.
Corrections welcome via a pull request.*
"""


# ---------------------------------------------------------------------------
# Telephony. The part that actually destroys the signal.
# ---------------------------------------------------------------------------

def mu_law_roundtrip(x: np.ndarray, mu: int = 255) -> np.ndarray:
    """
    G.711 μ-law: compand to 8 bits, then expand back.

    Note what this step is NOT. μ-law is logarithmic, which means it holds a
    roughly constant ~38 dB SNR across the whole dynamic range — a quiet
    fricative survives it about as well as a loud vowel. Linear 8-bit PCM
    collapses to ~11 dB on quiet signals; μ-law stays at ~34 dB. That is
    precisely why telephony adopted it.

    So the quantiser is the *good* part of a phone line, and it is not where
    the word errors come from. The damage is done by the 4 kHz ceiling in
    to_telephony() below.

    (Measured, not assumed. See tools/why_telephony_hurts.py.)
    """
    x = np.clip(x, -1.0, 1.0)

    # Compress: logarithmic companding
    y = np.sign(x) * np.log1p(mu * np.abs(x)) / np.log1p(mu)

    # Quantise to 8 bits. This is the lossy step.
    y_q = np.round((y + 1.0) * 127.5)
    y_q = np.clip(y_q, 0, 255)
    y = y_q / 127.5 - 1.0

    # Expand back
    return np.sign(y) * (1.0 / mu) * (np.power(1.0 + mu, np.abs(y)) - 1.0)


def to_telephony(x: np.ndarray, sr: int = SR) -> np.ndarray:
    """
    Simulate an 8kHz G.711 phone line, then hand it back at 16kHz.

    This is where the errors are born. Sampling at 8 kHz puts the Nyquist limit
    at 4 kHz, so every component above 4 kHz is not degraded — it is deleted.
    Nothing downstream can recover it.

    That band is where the sibilants live. /s/, /sh/, /f/, /th/ carry most of
    their energy between 4 and 8 kHz. Below the ceiling they become nearly
    indistinguishable from each other, which is why phone ASR confuses "send"
    and "spend", and why it degrades hardest on languages whose contrasts sit
    in fine spectral detail.

    The upsample at the end restores nothing. It exists only because Whisper
    demands 16 kHz input.
    """
    down = librosa.resample(x, orig_sr=sr, target_sr=8_000, res_type="kaiser_fast")
    companded = mu_law_roundtrip(down)
    return librosa.resample(companded, orig_sr=8_000, target_sr=sr, res_type="kaiser_fast")


# ---------------------------------------------------------------------------
# Scoring
# ---------------------------------------------------------------------------

def normalize(text: str) -> str:
    """
    Minimal normalisation: lowercase, strip punctuation, collapse whitespace.

    The full three-condition normaliser (strict / standard / lenient) lives in
    the repo. It matters, and the spread between the conditions is itself a
    result. This Space uses the simple version so the demo stays legible.
    """
    import re
    text = text.lower().strip()
    text = re.sub(r"[.,!?;:\"'’‘“”\-—–()\[\]{}/\\]", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def wer(ref: str, hyp: str) -> float | None:
    ref, hyp = normalize(ref), normalize(hyp)
    if not ref:
        return None
    return jiwer.wer(ref, hyp)


# ---------------------------------------------------------------------------
# The demo
# ---------------------------------------------------------------------------

def run_test(audio, language, reference):
    if audio is None:
        return "Upload or record some audio first.", "", "", ""

    sr, x = audio
    x = x.astype(np.float32)
    if x.ndim > 1:                      # stereo -> mono
        x = x.mean(axis=1)
    peak = np.max(np.abs(x))
    if peak > 0:
        x = x / peak                    # normalise amplitude
    if sr != SR:
        x = librosa.resample(x, orig_sr=sr, target_sr=SR, res_type="kaiser_fast")

    if len(x) / SR > 30:
        return "Clip is over 30 seconds. Trim it and try again.", "", "", ""

    code = WHISPER_LANGS.get(language)
    routed = ""
    if code is None:
        routed = (
            f"\n\n> **Whisper has no language code for {language}.** "
            "Routing to the English decoder, which is what production systems "
            "silently do. The output below is the honest consequence of that."
        )
        code = "en"

    pipe = get_pipe()
    kw = {"language": code, "task": "transcribe"}

    clean_txt = pipe(x.copy(), generate_kwargs=kw)["text"].strip()
    tel_txt = pipe(to_telephony(x), generate_kwargs=kw)["text"].strip()

    verdict = f"### Studio (16 kHz)\n\n{clean_txt}\n\n### Phone line (8 kHz, G.711)\n\n{tel_txt}"

    if reference and reference.strip():
        w_clean, w_tel = wer(reference, clean_txt), wer(reference, tel_txt)
        delta = (w_tel - w_clean) * 100
        score = (
            f"| Condition | WER |\n|---|---|\n"
            f"| Studio 16 kHz | **{w_clean:.1%}** |\n"
            f"| Phone 8 kHz G.711 | **{w_tel:.1%}** |\n\n"
            f"**The phone line cost {delta:+.1f} percentage points.**"
        )
        if delta > 15:
            score += (
                "\n\nThat is the gap every vendor datasheet leaves out. "
                "Your calls are the second row. Your vendor quoted you the first."
            )
    else:
        score = (
            "*Paste what was actually said into the reference box to get a "
            "word error rate. Without a reference there is no score, only two "
            "transcripts to compare by eye.*"
        )

    return score, verdict + routed, clean_txt, tel_txt


# ---------------------------------------------------------------------------
# UI
# ---------------------------------------------------------------------------

with gr.Blocks(title="The Telephony Test") as demo:
    gr.Markdown(
        """
        # The Telephony Test

        Every speech vendor reports accuracy on clean studio audio.
        Almost every real African deployment is an 8 kHz phone call.

        Nobody publishes the second number. This measures it, on your audio,
        right now.
        """
    )

    with gr.Tab("Run the test"):
        with gr.Row():
            with gr.Column():
                audio_in = gr.Audio(sources=["upload", "microphone"], type="numpy",
                                    label="Audio (under 30 seconds)")
                lang_in = gr.Dropdown(list(WHISPER_LANGS), value="Kiswahili",
                                      label="Language")
                ref_in = gr.Textbox(lines=3, label="What was actually said (optional)",
                                    placeholder="Type the true transcript to get a WER")
                go = gr.Button("Run", variant="primary")
            with gr.Column():
                score_out = gr.Markdown(label="Score")
                text_out = gr.Markdown(label="Transcripts")

        with gr.Accordion("Raw output", open=False):
            clean_out = gr.Textbox(label="16 kHz")
            tel_out = gr.Textbox(label="8 kHz G.711")

        go.click(run_test, [audio_in, lang_in, ref_in],
                 [score_out, text_out, clean_out, tel_out])

    with gr.Tab("Who supports what"):
        gr.Dataframe(
            value=COVERAGE_ROWS,
            headers=["Language", "Speakers (M)", "Whisper", "Deepgram Nova", "Google STT"],
            interactive=False,
        )
        gr.Markdown(COVERAGE_NOTE)

    with gr.Tab("Method"):
        gr.Markdown(
            """
            ### What this does

            1. Resamples your audio to 16 kHz and transcribes it with `openai/whisper-small`.
            2. Downsamples to 8 kHz, applies G.711 μ-law companding, upsamples back to 16 kHz,
               and transcribes again.
            3. Scores both against your reference, if you gave one.

            The second path is a phone call. The upsample restores nothing.
            Everything above 4 kHz is gone, and that band carries the fricatives.

            ### Honest limitations

            - `whisper-small`, not `large-v3`. Absolute numbers are worse than a
              production setup. **The gap between the two rows is the finding**, and
              the gap holds across model sizes.
            - Simulated telephony, not a real carrier. Real lines add jitter, packet
              loss and echo, so this is the optimistic case.
            - One clip is an anecdote. The repo runs stratified sets over hundreds
              of clips, which is what a result requires.

            ### Licence and ownership

            MIT. Built and given away by the **Leangoogs Language and AI Inclusion
            Foundation**. Contributions welcome, including from people who compete
            with us.

            Corrections to the coverage table are especially welcome. It is
            maintained by hand and vendors change support without telling anyone.
            """
        )

if __name__ == "__main__":
    demo.launch()
