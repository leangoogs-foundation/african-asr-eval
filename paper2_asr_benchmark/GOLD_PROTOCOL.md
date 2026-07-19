# Gold Standard Transcription Protocol
### Leangoogs AI — African Telephony ASR Benchmark

**Version 1.0 — 16 July 2026**
**Owner:** Samson Okeke (Data Lead)
**Languages:** Kiswahili, Nigerian Pidgin (v1); Igbo, Yorùbá, Hausa (v2)

---

## Why this document exists

The benchmark is only as good as the gold. If two of your annotators disagree with each other more than the machine disagrees with them, every number in the paper is junk and every invoice you send is fraud.

This protocol is also a product. Publishing it, and publishing the inter-annotator agreement it produces, is what makes Paper 2 an audit rather than an opinion. Almost no ASR benchmark reports inter-annotator agreement. Reporting it is free differentiation.

**Print this. Give it to every annotator. No exceptions, no local improvisation.**

---

## 1. The pipeline

```
Clip -> Annotator A (independent)
     -> Annotator B (independent)      <- A and B never see each other's work
     -> automatic comparison
     -> if IAA WER > 5%: Adjudicator C resolves
     -> gold transcript
```

**Independence is non-negotiable.** If A and B discuss the clip, agreement becomes meaningless and the number you publish is a lie.

---

## 2. Core rule: verbatim

Write what was **said**, not what was **meant**.

| Keep | Example |
|---|---|
| Filler | `ehm`, `eh`, `mmm`, `abi` |
| False starts | `I wan- I want make you send am` |
| Repetitions | `send send the money` |
| Self-corrections | `on Monday no on Tuesday` |
| Stutters | `the the money` |

**Do not** clean up grammar. **Do not** complete unfinished words. **Do not** translate.

The machine will be scored against what was actually said. If your gold is tidied up, you are punishing the machine for your editing.

---

## 3. Markup

| Mark | Use | Example |
|---|---|---|
| `[unk]` | Inaudible word | `send [unk] naira` |
| `[unk:2]` | 2 inaudible words | `he say [unk:2] tomorrow` |
| `[noise]` | Non-speech (door, horn, beep) | `[noise] hello` |
| `[laugh]` | Laughter | `[laugh] no be so` |
| `[overlap]` | Two speakers at once | `[overlap]` |
| `[foreign]{xx}` | Code-switch span | see §4 |

**Drop rule:** any clip where `[unk]` tokens exceed **10% of words** is dropped from the set. Record it in the drop log with the reason. Do not guess.

---

## 4. Code-switching — the axis the whole paper turns on

Mark every foreign-language span **inline** with its language tag.

```
nataka ku[send]{eng} pesa kwa [account]{eng} yangu
I go [check]{eng} am for the [system]{eng} now
abeg [transfer]{eng} the money give am
```

Tags: `{eng}` `{swa}` `{ibo}` `{yor}` `{hau}` `{pcm}` `{ara}` `{fra}`

**Density is computed automatically** from these tags, and every clip is then bucketed:

| Bucket | Foreign token share |
|---|---|
| `none` | 0% |
| `light` | under 10% |
| `heavy` | over 25% |

(Clips landing between 10–25% are labelled `moderate` and reported separately.)

The markup is removed before scoring. It exists purely to build the stratification. **This is the contribution of the paper** — existing benchmarks treat language as a fixed label per clip. Real calls do not work that way.

---

## 5. Orthography — one standard, written down, no exceptions

### Kiswahili
- **Standard Coastal orthography.** Not Sheng spelling, even when the speaker is speaking Sheng — the *word* is Sheng, the *spelling* is standardised.
- Sheng lexical items with no standard spelling: use the list in `orthography/swahili_sheng.tsv`. If a word is not on the list, **add it to the list**, do not improvise.
- Agglutinated words stay as one word: `hawakuniambia`, never `hawa ku ni ambia`.

### Nigerian Pidgin
Pidgin has no official orthography. **We pick one and we document it.** This is the single largest source of disagreement, so it gets the most rules.

Fixed spellings:

| Use | Not |
|---|---|
| `dey` | `de`, `they` |
| `abeg` | `a beg`, `abegg` |
| `wetin` | `watin`, `wetin'` |
| `na` | `naa` |
| `wey` | `we` |
| `sabi` | `sabby` |
| `don` | `dun` |
| `una` | `unah` |
| `comot` | `komot` |
| `wan` | `won` |
| `oga` | `ogah` |
| `make` | `mek` |
| `abi` | `abii` |

Full list: `orthography/pidgin_standard.tsv`. Add to it, never deviate from it.

### Igbo and Yorùbá (v2)
- **Diacritics are MANDATORY.** `ákwá` / `àkwà` / `ákwà` / `àkwá` are four different words. An annotator who omits tone marks has produced garbage.
- Igbo: Ọ́nwụ́ orthography.
- Yorùbá: standard orthography with full tone marking and sub-dots.
- The stripped condition is generated **programmatically** from the diacritized gold. Annotators only ever write the diacritized form, once.

### Hausa
- Boko orthography. Hooked letters `ɓ ɗ ƙ ƴ` are distinct letters, not diacritics. They are never stripped.

---

## 6. Numbers and currency

Write **as spoken**, not as a numeral.

| Said | Write | Not |
|---|---|---|
| "five thousand naira" | `five thousand naira` | `₦5000` |
| "two five zero zero" | `two five zero zero` | `2500` |
| "five k" | `five k` | `5000` |
| "elfu tano" | `elfu tano` | `5000` |

The normalizer handles conversion. The annotator's job is to record speech.

---

## 7. Quality gates

| Gate | Threshold | Action if failed |
|---|---|---|
| **Inter-annotator WER** | under 5% | Retrain annotators. Re-do the batch. |
| **`[unk]` rate per clip** | under 10% | Drop the clip, log it |
| **Orthography violations** | 0 | Reject the batch, retrain |
| **Missing diacritics (ibo/yor)** | 0 | Reject the batch |
| **Adjudication rate** | under 20% of clips | If higher, the protocol is unclear — fix the protocol, not the annotators |

**Report the IAA number in the paper.** If it is 6%, publish 6% and say so. A stated limitation is credibility. A hidden one is a retraction.

---

## 8. Calibration set — do this before anything else

Before any customer audio is touched:

- **2 hours Kiswahili**, 2 annotators + adjudicator
- **2 hours Nigerian Pidgin**, 2 annotators + adjudicator

Compute IAA. If it is above 5%, the protocol is broken and you fix it now, not after a customer has paid you.

This calibration set is also the paper's own gold data, and it is the only spontaneous-speech data in the study. Treat it accordingly.

---

## 9. What to record per clip

| Field | Source |
|---|---|
| `clip_id` | assigned |
| `gold_text` | adjudicated transcript |
| `annotator_a_text` | raw, kept for IAA |
| `annotator_b_text` | raw, kept for IAA |
| `iaa_wer` | computed |
| `adjudicated` | bool |
| `language` | assigned |
| `code_switch` | computed from tags |
| `speaker_gender` | annotator judgement: M / F / unknown |
| `accent_region` | annotator judgement, from a fixed list |
| `duration_s` | computed |
| `snr_db` | computed |
| `unk_rate` | computed |
| `source` | flores / commonvoice / broadcast / customer |
| `consent_basis` | licence or customer contract clause |

**`consent_basis` is not optional.** Customer audio without a documented consent basis is a liability, not an asset. Get the clause into the audit contract before the first byte arrives.

---

## 10. Annotator payment and pace

- Expect **8x real-time** for gold transcription of spontaneous code-switched telephony audio. One hour of audio is roughly one working day.
- Two annotators per clip means **16x real-time** per hour of gold.
- Budget accordingly. 100 hours of gold is roughly 1,600 annotator-hours.

Do not compress this. A rushed gold set produces a benchmark that a vendor can dismantle in public, and that is a worse outcome than not publishing.

---

*The gold is the product. The paper is the receipt.*
