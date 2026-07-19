# Tonight

Everything below is done by one person, alone, on a laptop. Nothing here needs
Mohmoh, Samson, a GPU, or a customer.

---

## 0. Prove it runs (2 minutes)

```bash
python3 tools/why_telephony_hurts.py
```

No dependencies beyond numpy. If that prints, your environment is fine.

**Read the output.** It caught a real error in our own documentation — we had
claimed μ-law quantisation was destroying the consonants. It isn't. The 4 kHz
ceiling is. The script exists so anyone can re-derive the claim rather than
trust us, which is the whole posture of this project.

---

## 1. Make it public (20 minutes)

This is the step that has been outstanding for months. The code is written. It
is not published. Those are different things, and only one of them is proof of
work.

```bash
cd africa-nlp-benchmarks
git init
git add .
git commit -m "Initial: WER harness, telephony conditions, coverage table"
```

On GitHub, create the org `leangoogs-foundation` (**the Foundation, not the
company** — this is the firewall, and it starts here or it never starts), then:

```bash
git remote add origin git@github.com:leangoogs-foundation/african-asr-eval.git
git branch -M main
git push -u origin main
```

**You now have a public, timestamped artifact.** That is more than Leangoogs
has produced in eight months of governance libraries and workforce plans.

---

## 2. Deploy the Space (30 minutes)

```bash
pip install huggingface_hub
huggingface-cli login
huggingface-cli repo create the-telephony-test --type space --space_sdk gradio

git clone https://huggingface.co/spaces/<your-org>/the-telephony-test
cp space/* the-telephony-test/
cd the-telephony-test
git add . && git commit -m "The Telephony Test" && git push
```

First boot takes ~5 minutes while it pulls `whisper-small`. Then test it on
your own voice.

**What you now have a link to:** a live tool where anyone on earth uploads a
clip and watches an 8 kHz phone line eat the accuracy. That link goes in the
YC application, in the BPO emails, and in the Masakhane post.

One link, three jobs.

---

## 3. Get audio (1 hour, tonight)

You speak Pidgin. That is not a small thing — it means you are not blocked on
anyone.

```bash
pip install yt-dlp
mkdir -p data/raw

# Nigerian Pidgin: BBC News Pidgin has a large public broadcast archive
yt-dlp -x --audio-format wav -o "data/raw/pidgin_%(id)s.%(ext)s" \
  "<url of a BBC Pidgin news clip>"

# Trim to 10-30 second clips at 16kHz mono
ffmpeg -i data/raw/pidgin_XXX.wav -ar 16000 -ac 1 -t 30 data/clips/p001.wav
```

Twenty clips is enough to start. Thirty seconds each. Ten minutes of audio.

**On rights:** broadcast audio is copyrighted. It is fine for internal
measurement. It is **not** fine to publish as a corpus, and the CC-BY corpus
must come from donated or public-domain audio. Do not blur that line — the
whole Foundation structure dies on it.

---

## 4. Transcribe it yourself (2 hours, Saturday)

You. Your ears. A text editor.

```
data/clips/p001.wav -> data/gold/p001.txt
```

Rules from `paper2_asr_benchmark/GOLD_PROTOCOL.md`. The ones that matter:

- Verbatim. Keep the false starts, keep the "eh", keep the repetition
- Mark code-switch spans: `abeg make you [transfer]{eng} am now`
- Mark inaudible `[unk]`. Drop any clip over 10% `[unk]`
- Pick one Pidgin orthography and never deviate. Write your choice down

Twenty clips at 8× real-time is about ninety minutes. That is your Saturday,
and it is the single highest-value ninety minutes available to you this month,
because **it is the thing that cannot be faked, outsourced, or written by me.**

---

## 5. The first number (Sunday)

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cd paper2_asr_benchmark/src
python run_benchmark.py --manifest ../../data/manifest.csv
```

You will get a table: WER by system, by language, by condition.

**That number has never existed.** Nobody has published a measured word error
rate for production ASR on real Nigerian Pidgin telephony audio. Not Google,
not Deepgram, not Masakhane, not a single paper.

By Sunday night you would be the only person on earth holding it.

---

## What you do with it Monday

Post the number. Not a launch, not a thread about sovereignty. One chart, one
paragraph, one link to the repo:

> Whisper has no language code for Nigerian Pidgin. 120 million speakers.
> We measured what happens anyway, on real telephony audio, and published the
> harness so you can check us. [chart] [link]

Then send it to ten BPOs as the sample report.

---

## The order, and why it is this order

| | |
|---|---|
| **Tonight** | Push the repo. Deploy the Space. Pull 20 clips |
| **Saturday** | Transcribe them yourself. 90 minutes |
| **Sunday** | Run the benchmark. Get the number |
| **Monday** | Publish it. Ten emails |
| **July 27** | YC, with a live link and a real result in it |

Nine days. One person. No permission required from anybody.

---

## The one honest warning

The MVP you asked for is not a from-scratch Conformer trained on Igbo. That
needs a thousand hours of gold audio you do not have and will not have this
year, and no amount of will changes it.

**The MVP is the measurement.** It is real, it is novel, it is publishable, it
is sellable at $2,000 a time, and it is the only version of this that one
person can ship this weekend.

The model comes after the data. The data comes after someone pays you to take
it. The audit is how someone pays you to take it.

Do not skip to the model. That is the order that has kept you at zero.
