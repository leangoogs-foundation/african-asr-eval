# The Beginner's Guide to Shipping This — Windows Edition

Written for your actual machine: an ASUS ROG G16 running Windows.

Good news first: that laptop has an NVIDIA RTX graphics card, which is a real
AI machine. Most people doing this work rent that hardware by the hour. Yours
is paid for. We won't need the GPU for the first run, but it matters later.

You taught Python for five years, so this guide does **not** explain code. It
explains the part that's new: git, GitHub, Hugging Face, and audio tools — the
*shipping* pipeline. Fiddly the first time, ordinary the fifth time.

**How to use this:** one Session at a time. Each ends with a checkpoint saying
"you now have X." Get there, stop, breathe. The honest schedule is at the end.

**The one Windows habit to learn:** your Terminal is called **PowerShell**.
Press the **Start** button, type `powershell`, and hit Enter. A blue-black
window opens. Every grey box in this guide gets pasted into that window.
(Paste with right-click or `Ctrl+V`, then press Enter to run.)

---

# Session 0 — Lay out your tools (30 minutes, once)

**Goal:** four tools installed. You never repeat this session.

Open PowerShell (Start → type `powershell` → Enter).

### 1. Check Python

```
python --version
```

Note: on Windows it's `python`, not `python3`.

You want `Python 3.9` or higher. If instead Windows opens the Microsoft Store,
or says "not recognized":
1. Go to **python.org/downloads** and download the installer.
2. Run it, and **tick the box that says "Add python.exe to PATH"** — this
   checkbox is the single most common thing beginners miss on Windows. It is on
   the very first screen of the installer.
3. Close PowerShell, open it again (it only learns about new tools on restart),
   and run `python --version` again.

### 2. Install git and the GitHub helper together

Windows has a built-in installer called `winget`. Use it:

```
winget install --id Git.Git -e
winget install --id GitHub.cli -e
```

Each one asks you to agree to terms; type `y` if prompted. When both finish,
**close PowerShell and open it again** (same reason as above), then check:

```
git --version
gh --version
```

Both should print version numbers.

### 3. Tell git who you are (once, forever)

```
git config --global user.name "Prince Onyeji"
git config --global user.email "the-email-you-use-for-github@example.com"
```

Nothing prints. Silence means it worked.

### 4. Install ffmpeg (the audio swiss-army knife)

```
winget install --id Gyan.FFmpeg -e
```

Close and reopen PowerShell once more, then:

```
ffmpeg -version
```

If it prints a wall of text, you're done.

> ✅ **You now have:** Python, git, gh, and ffmpeg. The whole toolbox.

---

# Session 1 — Put your code on the internet (20 minutes)

**Goal:** the harness stops being a folder on your laptop and becomes a public,
dated page with your name on it. This is the step that has been missing for
months.

### 1. Unzip the project

1. Download `african-asr-eval-shippable.zip` from our chat.
2. Find it in your **Downloads** folder, right-click → **Extract All** →
   Extract.
3. You now have a folder `Downloads\african-asr-eval`.

In PowerShell, walk into it:

```
cd $HOME\Downloads\african-asr-eval
```

(`cd` = change directory. `$HOME` is your user folder, like `C:\Users\Prince`.)

Check you're in the right place:

```
dir
```

You should see `README.md`, `LICENSE`, `tools`, `space`, and the two paper
folders. If you see another `african-asr-eval` folder inside instead, go one
level deeper: `cd african-asr-eval`.

### 2. Create the Foundation's home on GitHub

In your browser:
1. Go to **github.com**, sign in (or create a free account).
2. Top-right **+** menu → **New organization** → choose the **Free** plan.
3. Name it exactly: **`leangoogs-foundation`**

**Why an organization, not your personal account:** this repository belongs to
the *Foundation*, not the company. That separation is the wall the entire
data-trust story stands on, and it starts with this click. Free now, painful to
fix later.

### 3. Log git into GitHub

```
gh auth login
```

Answer with arrow keys and Enter:
- **GitHub.com**
- **HTTPS**
- **Login with a web browser**

It shows a short code and opens your browser. Paste the code, click authorize.
This step used to stump everyone; `gh` just did the hard part.

### 4. Turn the folder into a tracked project

```
git init
git add .
git commit -m "First commit: the ASR telephony harness"
```

You'll see a list of files and something like `20 files changed`. Good.
(The `.gitignore` in the box quietly keeps audio files and secret keys from
ever being uploaded. That safety rail is already installed.)

### 5. Publish — one command

```
gh repo create leangoogs-foundation/african-asr-eval --public --source=. --remote=origin --push
```

This creates the repository *and* uploads your code in one move. It prints a
link like `https://github.com/leangoogs-foundation/african-asr-eval`.

Open that link in your browser and look at it.

> ✅ **You now have:** public, timestamped proof of work — more than Leangoogs
> has shipped in eight months. Don't send the link to anyone yet; Session 2
> makes it much more impressive.

---

# Session 2 — Put the live demo online (30 minutes)

**Goal:** a web page where anyone on earth can upload a voice clip and watch a
phone line wreck the transcription.

### 1. Hugging Face account

Go to **huggingface.co**, sign up free. (It's "GitHub for AI models & demos.")

### 2. The Foundation's home there too

Avatar menu → **New Organization** → name it **`leangoogs-foundation`**.
Same wall, same reason.

### 3. Get a token (their word for a key)

1. Avatar → **Settings** → **Access Tokens** → **New token**.
2. Name: `laptop`. Role: **Write**. Create.
3. Copy the long string somewhere safe. Treat it as a password.

### 4. Install the Hugging Face tool and log in

```
pip install huggingface_hub
huggingface-cli login
```

Paste the token when asked. **You won't see anything appear as you paste — the
field is hidden on purpose.** Just paste once and press Enter.

### 5. Create the Space

```
huggingface-cli repo create the-telephony-test --type space --space_sdk gradio --organization leangoogs-foundation
```

It prints the Space's address. **Copy it** — you need it in the next step.

### 6. Put the three demo files in

```
git clone THE_ADDRESS_IT_JUST_PRINTED
copy space\app.py the-telephony-test\
copy space\requirements.txt the-telephony-test\
copy space\README.md the-telephony-test\
cd the-telephony-test
git add .
git commit -m "The Telephony Test"
git push
cd ..
```

(Windows uses `copy` and backslashes `\` where Linux uses `cp` and `/`. Same
idea.)

### 7. Watch it build

Open the Space address in your browser. It shows **Building** for ~5 minutes
while it downloads the speech model, then goes live.

Click the microphone, record ten seconds of yourself, press **Run**. Watch the
8 kHz phone-line row come out worse than the clean row.

> ✅ **You now have:** one live link that does three jobs — YC demo, BPO sales
> sample, and Masakhane contribution.

---

# Session 3 — Gather audio (45 minutes)

**Goal:** ~20 short Nigerian Pidgin clips on your laptop.

You speak Pidgin — that's why we start here and not Swahili. You don't need
anyone's ear but your own.

### 1. Install the downloader

```
pip install yt-dlp
```

### 2. Find a source

Open **bbc.com/pidgin** or search YouTube for **"BBC News Pidgin"**. Pick a
clip with real Pidgin speech. Copy its URL from the address bar.

### 3. Download just the audio

Back in PowerShell, in the `african-asr-eval` folder:

```
mkdir data\raw, data\clips, data\gold
yt-dlp -x --audio-format wav -o "data\raw\source.%(ext)s" "PASTE_THE_URL_HERE"
```

Keep the quotes around the URL.

### 4. Auto-chop into clips

```
ffmpeg -i data\raw\source.wav -f segment -segment_time 20 -ar 16000 -ac 1 data\clips\p%03d.wav
```

Open the `data\clips` folder in File Explorer. You'll see `p000.wav`,
`p001.wav`... Listen briefly; keep ~20 with clear speech, delete music/silence.

> ⚠️ **The one rule you must not break.** This BBC audio is fine for *private
> measurement*. It is **not** yours to publish as the Foundation's open corpus —
> that must be donated or public-domain audio. Keep the two piles separate from
> day one. Mixing them is the one mistake that poisons the clean-data story
> you've spent a year building.

> ✅ **You now have:** real raw material, not a demo.

---

# Session 4 — Transcribe them yourself (90 minutes, Saturday)

**Goal:** for each clip, a text file of exactly what was said. The one part of
this project that cannot be downloaded, automated, or delegated. Your ear is
the instrument, and it's why the number will be trustworthy.

### The method

Each `data\clips\p001.wav` gets a matching `data\gold\p001.txt` with the true
words. **Same name, different folder** — that pairing is how the script finds
them.

Play a clip (double-click opens it in Media Player). Type what you hear into
Notepad. **File → Save As** → navigate to `data\gold` → filename `p001.txt` →
in the "Save as type" dropdown pick **All files** and in Encoding pick
**UTF-8**. Repeat.

(The UTF-8 choice matters once you transcribe Yorùbá or Igbo later — it's what
lets ẹ, ọ, ị survive. Build the habit now.)

### The five rules that matter

1. **Verbatim.** Keep false starts, "eh", repeated words. Don't tidy the
   grammar.
2. **Mark English switches:** `abeg make you [transfer]{eng} the money now`.
3. **Mark what you can't hear** as `[unk]`. A clip over ~10% `[unk]` gets
   deleted.
4. **One spelling, always.** Pidgin has no official orthography. Choose your
   spelling for each common word and never vary it. Write choices on a sticky
   note. Consistency beats correctness here.
5. **One clip, one file.**

Twenty clips ≈ ninety minutes. Eight minutes of work per minute of audio is
not you being slow — it's what honest transcription costs, and it's exactly
why you'll charge for it later.

> ✅ **You now have:** gold transcripts. The first thing in this project only
> you could have made.

---

# Session 5 — The first number (Sunday, 30 min + one big download)

**Goal:** measure what a phone line does to the industry's default model on
your audio. A number that exists nowhere else.

### 1. Clean workspace + install

In PowerShell, inside `african-asr-eval`:

```
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

- A "venv" is a private sandbox so this project's libraries don't collide with
  anything else on your machine. After the second line, `(.venv)` appears at
  the start of your prompt — that's how you know you're inside it.
- **If PowerShell refuses with a red "running scripts is disabled" message**
  (common on fresh Windows), run this once and try again:
  `Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser`
- **`torch` is ~2 GB. Be patient.** One-time cost.

### 2. Run it

```
python tools\first_number.py --lang pidgin
```

First run downloads the speech model (~460 MB, once). Then it prints the
table: clean 16 kHz on the left, phone-line 8 kHz on the right, penalty at the
end.

Because Whisper has no Pidgin token, the script announces it's routing Pidgin
through the English decoder — exactly what production systems do silently.
**That routing is your headline, not a bug.**

### If something complains

| Red text says | It means | Fix |
|---|---|---|
| `ffmpeg not found` | Session 0 step 4 skipped, or PowerShell not restarted | Install / reopen |
| `No clip/transcript pairs found` | Name mismatch | `p001.wav` needs `p001.txt`, spelled identically |
| `running scripts is disabled` | Windows default | The `Set-ExecutionPolicy` line above |
| Anything else | — | Copy the exact red text into our chat with the session number |

### Optional, later: wake up the RTX

Everything above runs on your CPU — fine for 20 clips. When you scale to
hundreds, your GPU makes Whisper 5–10× faster. One line inside the venv:

```
pip install torch --index-url https://download.pytorch.org/whl/cu121
```

Not tonight. The number first.

> ✅ **You now have:** a measured word error rate for production ASR on real
> Nigerian Pidgin telephony audio. Screenshot it. Nobody — not Google, not
> Deepgram, not one paper — has published this. Sunday night, you're the only
> person on earth holding it.

---

# What Monday is for

1. Post the number. One chart, one paragraph, one repo link. Not a sovereignty
   essay — the finding and the tool.
2. Send the same thing to ten Lagos/Nairobi BPOs as the sample of a paid audit.
3. Put the live Space link in the YC application.

---

# The honest schedule

| When | Sessions | Time | You end with |
|---|---|---|---|
| **Tonight** | 0, 1, 2 | ~80 min | Public repo + live demo online |
| **Saturday** | 3, 4 | ~2.5 hrs | Audio gathered and transcribed |
| **Sunday** | 5 | ~40 min | The first number |
| **Monday** | — | ~1 hr | Posted, ten emails sent |
| **July 27** | — | — | YC submitted, with a live link and a real result |

Six short sessions. One person. One Windows laptop that's better equipped for
this than most startup MacBooks. No step depends on a teammate showing up.

---

# If you get stuck

Two kinds of stuck, two moves:

- **A command errors out.** Copy the exact red text into our chat with the
  session and step number. First-time Windows errors are almost always one of
  five things, and I'll know which on sight.
- **You're staring at it, not starting.** That's not a technical problem, and
  you know it's the pattern. The cure is one line, right now:
  `python --version`. Momentum comes from the first keystroke, not from
  feeling ready.
