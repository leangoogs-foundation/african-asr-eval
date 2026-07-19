"""
tokenizers_registry.py — uniform interface over every tokenizer we test.

Each entry exposes:
    encode(text) -> list[int]
    decode_piece(id) -> str   (or None if unsupported)

Gated HF models (Llama, Gemma) need `huggingface-cli login` first.
Closed tokenizers we cannot access get recorded as omissions — and the
omission goes in the paper's limitations section, because "we could not
audit this vendor" is itself a finding.

License: MIT
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable


@dataclass
class Tok:
    name: str
    family: str                 # frontier_closed | open_weights | multilingual | speech | ours
    encode: Callable[[str], list]
    decode_piece: Callable[[int], str] | None = None
    vocab_size: int | None = None
    note: str = ""


# ---------------------------------------------------------------------------
# tiktoken (OpenAI)
# ---------------------------------------------------------------------------

def load_tiktoken(encoding_name: str) -> Tok:
    import tiktoken
    enc = tiktoken.get_encoding(encoding_name)

    def _decode_piece(tid: int) -> str:
        # tiktoken decodes to bytes; a lone continuation byte means fallback
        b = enc.decode_single_token_bytes(tid)
        try:
            return b.decode("utf-8")
        except UnicodeDecodeError:
            return "\udcff"  # sentinel that _is_byte_fallback won't match;
                             # handled by decode_bytes path below instead

    def _encode(text: str) -> list:
        return enc.encode(text)

    return Tok(
        name=f"openai/{encoding_name}",
        family="frontier_closed",
        encode=_encode,
        decode_piece=_decode_piece,
        vocab_size=enc.n_vocab,
    )


# ---------------------------------------------------------------------------
# HuggingFace
# ---------------------------------------------------------------------------

def load_hf(model_id: str, family: str, note: str = "") -> Tok:
    from transformers import AutoTokenizer
    tk = AutoTokenizer.from_pretrained(model_id, use_fast=True)

    def _encode(text: str) -> list:
        return tk.encode(text, add_special_tokens=False)

    def _decode_piece(tid: int) -> str:
        return tk.convert_ids_to_tokens(tid)

    return Tok(
        name=model_id,
        family=family,
        encode=_encode,
        decode_piece=_decode_piece,
        vocab_size=tk.vocab_size,
        note=note,
    )


# ---------------------------------------------------------------------------
# Our own SentencePiece models — the punchline of the paper
# ---------------------------------------------------------------------------

def load_sentencepiece(model_path: str, name: str) -> Tok:
    import sentencepiece as spm
    sp = spm.SentencePieceProcessor(model_file=model_path)

    return Tok(
        name=name,
        family="ours",
        encode=lambda t: sp.encode(t, out_type=int),
        decode_piece=lambda i: sp.id_to_piece(i),
        vocab_size=sp.get_piece_size(),
        note="trained from scratch on target language",
    )


# ---------------------------------------------------------------------------
# The registry
# ---------------------------------------------------------------------------

REGISTRY_SPEC = [
    # (loader, args, kwargs)
    (load_tiktoken, ("cl100k_base",), {}),
    (load_tiktoken, ("o200k_base",), {}),

    (load_hf, ("meta-llama/Llama-3.1-8B",), {"family": "open_weights",
                                             "note": "gated"}),
    (load_hf, ("google/gemma-2-9b",), {"family": "open_weights",
                                       "note": "gated"}),
    (load_hf, ("mistralai/Mistral-7B-v0.3",), {"family": "open_weights"}),
    (load_hf, ("Qwen/Qwen2.5-7B",), {"family": "open_weights"}),
    (load_hf, ("deepseek-ai/DeepSeek-V2-Lite",), {"family": "open_weights"}),

    (load_hf, ("facebook/nllb-200-distilled-600M",), {"family": "multilingual",
                                                      "note": "claims 200 langs"}),
    (load_hf, ("google/mt5-base",), {"family": "multilingual"}),
    (load_hf, ("FacebookAI/xlm-roberta-base",), {"family": "multilingual"}),
    (load_hf, ("google/byt5-base",), {"family": "multilingual",
                                      "note": "byte-level control; fertility ~= bytes/word"}),

    (load_hf, ("openai/whisper-large-v3",), {"family": "speech"}),

    (load_hf, ("castorini/afriberta_large",), {"family": "multilingual",
                                               "note": "African-specific control"}),
    (load_hf, ("Davlan/afro-xlmr-large",), {"family": "multilingual",
                                            "note": "African-specific control"}),
]


def build_registry(verbose: bool = True) -> tuple[list[Tok], list[dict]]:
    """
    Load every tokenizer we can. Record every one we cannot.

    The failures list goes straight into the paper's limitations section.
    Do not silently drop them.
    """
    loaded: list[Tok] = []
    failures: list[dict] = []

    for loader, args, kwargs in REGISTRY_SPEC:
        label = args[0]
        try:
            loaded.append(loader(*args, **kwargs))
            if verbose:
                print(f"  ok    {label}")
        except Exception as e:
            failures.append({"tokenizer": label, "reason": str(e)[:200]})
            if verbose:
                print(f"  FAIL  {label}  ({str(e)[:80]})")

    return loaded, failures
