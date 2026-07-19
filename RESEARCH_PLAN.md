# Two Papers, Six Weeks
### The OpenDiLoCo playbook, applied to African language infrastructure

**Prepared for:** Prince, Leangoogs AI Technologies
**Date:** 16 July 2026

---

## The pattern being copied

Prime Intellect's OpenDiLoCo (arXiv:2407.07852) was not a novel idea. It was DeepMind's method, reproduced rigorously, scaled 3x, run on real hardware across real continents, reported with an honest number, and given away with the code. Three authors. It shipped the same week as their revenue product.

Both papers below follow that shape exactly:

| OpenDiLoCo | Your Paper 1 | Your Paper 2 |
|---|---|---|
| Known method (DiLoCo) | Known method (BPE fertility) | Known method (WER/CER) |
| Undocumented at scale | Undocumented for African languages | Undocumented on African telephony |
| Real hardware, real number | Real corpora, real number | Real audio, real number |
| Code given away | Code given away | Code given away |
| Shipped with the marketplace | Ships with the audit business | **Is** the audit business |

Neither paper requires a novel research contribution. Both require rigour and publication. That is the whole point.

---

## Why this order

**Paper 1 is first because it is nearly free.** No audio, no annotators, no GPU. Text corpora that already exist, tokenizers that already exist, an afternoon of code. It can be done in two weeks by one person and it is currently unpublished.

**Paper 2 is second because it doubles as revenue.** The harness that produces Paper 2 is the same harness that produces the $2,000 customer audit. You build it once and it earns twice: as a credibility asset and as a service.

---

## Publication targets

| Venue | Fit | Timing |
|---|---|---|
| **arXiv (cs.CL)** | Primary. No review, immediate, citable, permanent | Day 1 of publication |
| **AfricaNLP workshop** | Colocated with ACL/EACL/ICLR. The exact audience | Check current CFP deadlines |
| **Masakhane community** | Circulate pre-print. This is the network, not the venue | Same week as arXiv |
| **LinkedIn** | The chart, not the paper. One image, one number, link to arXiv | Same day as arXiv |
| **GitHub + HuggingFace** | Code and results as datasets. This is what gets cited | Same day as arXiv |

**Rule, taken directly from Prime Intellect:** paper, code, and data all drop on the same day. A paper without a repo is a claim. A paper with a repo is an artifact.

---

# PAPER 1 — Tokenizer Fertility

## Working title

*The Tokenization Tax: Measuring Subword Fertility for Igbo, Yorùbá, Hausa, Nigerian Pidgin and Kiswahili Across Production Tokenizers*

## The one-sentence claim

Every major production tokenizer charges African language users a 2–5x tax in tokens, compute, latency and money for the same semantic content, and nobody has measured it systematically.

## Why this is publishable

- The method is trivial and uncontroversial. Nobody can attack it.
- The number is new. That makes it citable.
- It has direct commercial implications (API cost, context window, latency) which makes it press-worthy.
- It is a *measurement* paper. Measurement papers age well and get cited by people building things.

## The metrics

| Metric | Definition | Why |
|---|---|---|
| **Fertility** | total tokens / total words | The headline number |
| **Fertility ratio** | fertility(lang) / fertility(English) | The tax, expressed as a multiple |
| **Bytes per token** | total UTF-8 bytes / total tokens | Tokenizer-agnostic efficiency |
| **Continued-word rate** | fraction of words split into 2+ tokens | How often the tokenizer breaks a word at all |
| **Unknown/byte-fallback rate** | fraction of tokens that are raw byte fallbacks | Catastrophic failure indicator, esp. for diacritics |
| **Morpheme alignment** | do token boundaries coincide with real morpheme boundaries? | The linguistic finding, on a small hand-annotated subset |
| **Cost per 1M words** | fertility x published API price | The chart that travels |

## The tokenizers to test

Group them, because the grouping is itself a finding.

**Frontier / closed:**
- OpenAI `cl100k_base` (GPT-4 era)
- OpenAI `o200k_base` (GPT-4o era)
- Anthropic Claude tokenizer (if publicly accessible; if not, note the omission explicitly — that omission is itself a data point)

**Open weights:**
- Llama 3 / 3.1
- Gemma 2
- Mistral
- Qwen 2.5
- DeepSeek

**Multilingual-claiming:**
- NLLB-200
- mT5
- XLM-R
- ByT5 (byte-level control)

**Speech:**
- Whisper (multilingual)

**African-specific controls:**
- AfriBERTa / AfroXLMR / AfroLM, if their tokenizers are accessible
- **Your own SentencePiece models, trained from scratch per language** — this is the punchline

## The languages

| Language | Why | Typological note |
|---|---|---|
| **English** | Baseline. Everything is a ratio against this | Analytic, low morphology |
| **Kiswahili** | Nairobi branch language | Agglutinative, Bantu, heavy prefixing |
| **Igbo** | HQ language | Tonal, diacritics, some agglutination |
| **Yorùbá** | HQ language | Tonal, heavy diacritics, analytic-ish |
| **Hausa** | HQ language | Afroasiatic, hooked letters, tonal |
| **Nigerian Pidgin** | HQ language | English-lexified creole, no standard orthography |
| **Amharic** | Optional. Non-Latin script | Ge'ez script, extreme fertility expected |
| **isiZulu** | Optional. Bantu control against Kiswahili | Agglutinative, conjunctive orthography |

Pidgin is the interesting one. It is English-lexified, so an English tokenizer *should* handle it well. If fertility is still high, the finding is that it is the **orthography**, not the vocabulary, that breaks. Nobody has shown that.

## The corpora

Use only openly-licensed sources so the whole thing is reproducible. Document the license for each.

| Source | Coverage | Notes |
|---|---|---|
| **FLORES-200** | All target languages, parallel | **The most important one.** Parallel means the same *meaning* in every language, which is the only way fertility comparison is fair |
| **MasakhaNER / MasakhaNEWS** | Igbo, Yorùbá, Hausa, Swahili, Pidgin | Real news text, community-curated |
| **Wikipedia dumps** | Varies | Uneven quality, note it |
| **Common Crawl / OSCAR** | Varies | Noisy, use with caution |
| **Lafand-MT** | Nigerian languages | Parallel |
| **Your own annotated audio transcripts** | Pidgin, Swahili | Proprietary. Use as a held-out domain slice |

> **Methodological point that makes the paper serious:** fertility comparisons on non-parallel corpora are meaningless, because different corpora have different content. FLORES-200 is parallel across all your target languages. **Anchor on FLORES-200. Report everything else as secondary.** State this explicitly in the methodology section. It is the sentence that separates you from a blog post.

## The diacritic ablation

This is your novel contribution and it costs one extra run.

Run every corpus twice:
1. **Fully diacritized** (as written by native speakers)
2. **Stripped** (diacritics removed, as most web text actually appears)

Report fertility for both.

Expected finding: diacritized Yorùbá and Igbo have dramatically worse fertility, because the tokenizers were trained on stripped web text and fall back to bytes on `ẹ`, `ọ`, `ṣ`, `ị`, `ụ`, `ǹ`, `á`, `à`.

**The implication:** writing your language correctly costs more money than writing it wrong. That is a sentence that will travel further than anything else in the paper.

## The from-scratch comparison

Train SentencePiece unigram models on each language, vocab sizes 8k / 16k / 32k / 64k. Report fertility.

Expected: your 32k Igbo tokenizer achieves fertility near 1.2–1.5, versus 3–5 for cl100k.

**That table is the strategic asset.** It is empirical proof, published, that a from-scratch African tokenizer is 3x more efficient than anything shipping today. Every conversation you have with an investor, a bank, or NITDA for the next two years can point at it.

## Paper structure

```
1. Introduction
   The tokenization tax as an unmeasured, structural cost on African language users

2. Background
   2.1 BPE, WordPiece, Unigram
   2.2 Fertility as a metric (cite prior work: Rust et al. 2021, Ahia et al. 2023,
       Petrov et al. 2023 on tokenizer inequity)
   2.3 African language typology: agglutination, tone, diacritics, creoles

3. Method
   3.1 Corpora and the parallel-corpus requirement
   3.2 Tokenizer selection
   3.3 Metrics
   3.4 The diacritic ablation
   3.5 From-scratch SentencePiece baselines

4. Results
   4.1 Fertility across tokenizers and languages (the main table)
   4.2 The tax ratio (the main chart)
   4.3 Diacritized vs stripped
   4.4 Byte-fallback rates
   4.5 Morpheme boundary alignment (qualitative)
   4.6 From-scratch tokenizers

5. Implications
   5.1 API cost per 1M words by language
   5.2 Effective context window shrinkage
   5.3 Latency and throughput
   5.4 Downstream: what this means for training from scratch

6. Limitations
   Corpus quality, orthographic variation in Pidgin, closed tokenizer access

7. Conclusion

Appendix: full per-language, per-tokenizer tables
```

**Section 5 is what makes it travel.** Everyone can measure fertility. Almost nobody converts it into dollars and context windows. Do that conversion and the paper stops being a linguistics note and becomes an economics argument.

## The headline chart

One image. Bar chart. X-axis: languages. Y-axis: fertility ratio vs English. One bar per tokenizer, grouped.

English sits at 1.0. Everything else towers over it.

Title: **"The cost of your language, in tokens."**

That is the LinkedIn post. It needs no caption.

---

# PAPER 2 — ASR on African Telephony

## Working title

*Nobody Benchmarks 8kHz: Word and Character Error Rates for Production ASR Systems on Code-Switched African Telephony Audio*

## The one-sentence claim

Every production ASR vendor reports accuracy on clean 16kHz read speech, but African commercial voice traffic is 8kHz, noisy, and code-switched, and on that audio the systems degrade by a factor nobody has published.

## Why this is publishable

- **The 8kHz gap is real and undocumented.** Common Voice, FLEURS, and every academic benchmark use clean audio. Real call centres do not.
- The code-switch stratification is the novel axis. Existing benchmarks treat language as a fixed label.
- It is directly commercial, which means the press and the buyers both care.
- It is *adversarial to vendors*, which makes it interesting. Independent audits get read.

## Why it doubles as revenue

This harness **is** the customer audit. Same code, same normalizer, same report generator. Run it on public data, you get a paper. Run it on a customer's audio, you get $2,000 and 10 hours of in-domain data.

**Publish the paper first.** Then the outreach email stops being cold: *"We published the benchmark. Here's what it says about your language. Want it run on your audio?"*

That converts the paper into a lead-generation asset. Prime Intellect's marketplace and paper shipped the same week for exactly this reason.

## The stratification axes

This is the actual contribution. Not "WER on Swahili" but WER as a function of:

| Axis | Levels |
|---|---|
| **Sample rate** | 16kHz (original) vs 8kHz (telephony-downsampled) |
| **Code-switch density** | none / light (<10% foreign tokens) / heavy (>25%) |
| **Noise** | clean / moderate / heavy (measured SNR, not vibes) |
| **Codec** | uncompressed / G.711 μ-law / GSM / Opus |
| **Speaker gender** | M / F |
| **Accent region** | e.g. Nairobi-Sheng / coastal Swahili; PH / Lagos / Enugu Pidgin |
| **Diacritization of reference** | diacritized / stripped |

The 8kHz-vs-16kHz contrast on the *same clips* is the cleanest experiment in the paper. Take FLEURS Swahili at 16kHz, downsample to 8kHz, add G.711, run both. Same audio, same reference, one variable.

## The systems to benchmark

| System | Type |
|---|---|
| Whisper large-v3 | Open, self-hosted |
| Whisper large-v3-turbo | Open, self-hosted |
| Deepgram Nova | Commercial API |
| AWS Transcribe | Commercial API |
| Google STT (Chirp) | Commercial API |
| Azure Speech | Commercial API |
| MMS (Meta) | Open, claims 1000+ languages |
| Seamless M4T v2 | Open |
| **Your Conformer** | When it exists. Paper 2 can publish without it |

Note: Paper 2 does **not** require your model to exist. It is an audit of others. That is why it can ship in six weeks.

## The corpora

| Source | Use |
|---|---|
| **FLEURS** | Swahili, Yorùbá, Hausa, Igbo. Read speech, 16kHz. The downsampling control |
| **Common Voice** | Swahili, Yorùbá. Volunteer-read |
| **NaijaVoices / other Nigerian sets** | Check current availability |
| **Public broadcast / podcast audio** | Real spontaneous speech. You must transcribe it to gold yourself |
| **Your own gold set** | The 4-hour calibration set: 2h Swahili, 2h Pidgin |

**The honest limitation, stated up front:** FLEURS and Common Voice are read speech. Real calls are spontaneous. Your own gold set covers spontaneous audio but is small. Say so. A limitation stated is credibility; a limitation hidden is a retraction.

## The gold standard protocol

The paper lives or dies on this. It is also the thing you sell.

- Two annotators transcribe independently, third resolves disagreement
- Verbatim: keep filler, false starts, repetitions
- Code-switch spans marked inline: `nataka ku[send]{eng} pesa`
- Inaudible marked `[unk]`; clips over 10% `[unk]` are dropped
- Fixed orthography per language, documented, no exceptions
- **Diacritics mandatory** in the reference. Then the stripped condition is created programmatically, so both conditions come from one annotation pass
- **Report inter-annotator WER.** Target under 5%. If your humans disagree more than that, every downstream number is junk

Publishing the protocol *and* the inter-annotator agreement number is what makes this an audit rather than an opinion. Almost no ASR benchmark reports IAA. Reporting it is free differentiation.

## The normalization question

This is where you can be attacked, so pre-empt it.

Every WER number depends on normalization choices: numbers, punctuation, casing, spelling variants. Vendors exploit this to report flattering numbers.

**Your defence:** publish the normalizer as code, and report WER under three conditions:
1. **Strict** — lowercase and punctuation stripping only
2. **Standard** — plus number normalization
3. **Lenient** — plus documented orthographic variant mapping (`abeg`/`biko`, `dey`/`de`)

Report all three. The spread between them is itself a finding about orthographic instability in Pidgin.

## Paper structure

```
1. Introduction
   The benchmark-reality gap: clean 16kHz read speech vs 8kHz code-switched calls

2. Related work
   FLEURS, Common Voice, MMS, Whisper evaluations
   What each of them does not measure

3. Method
   3.1 Data: sources, licensing, the spontaneous vs read distinction
   3.2 Telephony simulation: downsampling, codec application
   3.3 Gold protocol and inter-annotator agreement
   3.4 Normalization: the three conditions
   3.5 Systems and configurations
   3.6 Stratification axes

4. Results
   4.1 Headline WER/CER by system and language
   4.2 THE 8kHz PENALTY: same clips, two sample rates    <- the money result
   4.3 The code-switch cliff
   4.4 Codec degradation
   4.5 The WER/CER gap: morphology vs comprehension
   4.6 The diacritic penalty
   4.7 Noise and accent

5. Discussion
   5.1 Why the gap exists: training data distribution
   5.2 Commercial implications: QA cost, SLA risk
   5.3 What it would take to close it

6. Limitations
7. Conclusion
```

**Section 4.2 is the paper.** One table. Same clips, 16kHz vs 8kHz+G.711, per system, per language. If Whisper goes from 28% to 51% on Swahili, that single row is the entire contribution and every African voice AI conversation for two years cites it.

## The headline chart

Slope chart. Two points per system: 16kHz on the left, 8kHz on the right. Lines plunging to the right.

Title: **"What happens to your ASR when it meets a real phone call."**

## The second chart, for the audit business

WER vs code-switch density. X-axis: none / light / heavy. Y-axis: WER. One line per system, all climbing.

This is the chart you put in every customer audit report. The paper version uses public data. The customer version uses theirs. **Identical chart, different data, one is free marketing for the other.**

---

# The six-week schedule

| Week | Paper 1 | Paper 2 |
|---|---|---|
| **1** | Corpora acquired, harness running, first fertility table | Audit harness (from the earlier build guide) |
| **2** | Full runs, diacritic ablation, from-scratch SentencePiece | Gold protocol written; Samson starts 4h calibration set |
| **3** | Charts, draft sections 1-4 | FLEURS acquired, downsampling + codec pipeline built |
| **4** | Draft 5-7, internal review, **arXiv** | Full runs across 6 systems |
| **5** | LinkedIn, Masakhane circulation, AfricaNLP submission | Charts, draft |
| **6** | — | Review, **arXiv**, LinkedIn, outreach email rewritten around it |

**The whole point:** by Week 6 the audit outreach email is no longer cold. It attaches a published arXiv paper with the recipient's language in the title.

---

# Rules taken from Prime Intellect, verbatim

1. **Paper, code, data, same day.** No exceptions. A paper without a repo is a press release.
2. **Permissive licence.** MIT or Apache 2.0 on everything. They open-sourced under fully-permissive licences and it cost them nothing and bought them everything.
3. **Reproducibility is the contribution.** OpenDiLoCo's value was that anyone could re-run it. Ship a Docker image and a one-command script.
4. **Small team, named authors.** OpenDiLoCo had three. Put you, Mohmoh, and Samson on it. Real names build real reputations.
5. **Cadence over perfection.** Roughly every five months, escalating. Paper 1 does not need to be definitive. It needs to exist and be right.
6. **Ship the revenue product the same week.** Their marketplace and their paper launched seven days apart. Your audit outreach and your arXiv link do the same.

---

# What each paper buys you

| | Paper 1 | Paper 2 |
|---|---|---|
| **Cost** | ~2 weeks, one person, no GPU | ~4 weeks, plus annotation |
| **Credibility** | First systematic measurement | First independent audit |
| **Commercial** | Justifies the from-scratch tokenizer to investors | Directly generates audit leads |
| **Strategic** | Empirical proof the sovereignty thesis has a number attached | The Ramp-quote equivalent, before you have Ramp |
| **Risk** | Someone else publishes it first | Vendors dispute your normalization |

The risk column matters. **Paper 1's only real risk is that someone beats you to it**, and given the current pace of African NLP work that window is not open forever.

---

*Measure the thing nobody measured. Publish the number. Give away the code. Send the invoice the same week.*
