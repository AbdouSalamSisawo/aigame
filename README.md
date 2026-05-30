# 🌟 ABC Fun Learning — Adaptive AI-Driven Educational Game for Early Childhood Literacy

> **Course:** CCC1243 Artificial Intelligence  
> **School:** School of Computing and Informatics — Albukhary International University  
> **Submission:** 25th June 2026 via eLearning  
> **Weightage:** 15%

---

## 📖 Project Overview

**ABC Fun Learning** is an intelligent, adaptive educational game designed for kindergarten children aged **4–6 years old**. The game teaches **Letters**, **Vocabulary**, and **Basic Sentences** through a fun, colourful, child-friendly interface powered by real Artificial Intelligence.

The game does not merely present static questions. It uses a **rule-based adaptive AI engine** that continuously analyses each child's performance and adjusts difficulty, question selection, and hint delivery in real time — mimicking how a skilled human tutor would respond to a child's learning patterns.

---

## ✨ Key Features

| Feature | Description |
|---|---|
| 🤖 Adaptive AI | Dynamically adjusts difficulty based on the child's accuracy and speed |
| 🔄 Mistake Tracking | Detects repeated errors and injects targeted remediation questions |
| 💡 Intelligent Hints | 3-tier hint system: emoji → text hint → letter-by-letter guided hint |
| ⏱️ Session Timer | Visible countdown; session lasts 5–10 minutes (default 7 min) |
| 🎤 Voice User Interface | Captures microphone audio, converts to text, speaks back using TTS |
| 🌈 3 Difficulty Levels | Easy (letters) → Medium (vocabulary) → Smart Challenge (spelling/sentences) |
| 🎊 Animated Rewards | Confetti particle bursts, star ratings, score popups, celebration sounds |
| 📊 Live Score HUD | Real-time score, stars, accuracy %, streak counter, colour-coded timer |
| 🔊 Full Sound System | Background music, SFX, TTS narration — all with graceful fallback |
| 🖥️ 7-Screen Navigation | Welcome → Instructions → Mic Test → Gameplay → Level-Up → Summary → Replay |

---

## 🤖 AI Intelligence Explanation

### Adaptive Difficulty System

The AI engine (`ai_logic.py`) tracks three metrics:

1. **Correct Streak** — if the child answers 3 questions correctly in a row, the level increases.
2. **Wrong Streak** — if the child answers 2 questions wrongly in a row, the level decreases.
3. **Response Time** — faster correct answers award more stars; slower responses indicate struggle.

```
correct_streak ≥ 3  →  LEVEL UP
wrong_streak   ≥ 2  →  LEVEL DOWN
```

### Mistake Detection & Remediation

The AI stores a **mistake count per question** (`defaultdict`). When a question is answered wrongly `REMEDIATION_TRIGGER` (2) times, a copy of that question is placed into a **remediation queue** and injected as the next question the child sees — with "Let's try again!" prepended.

### Confusion Pattern Detection

Common confusable pairs (B/D, P/Q, M/N, C/G, etc.) are tracked. When the same pair is confused repeatedly, the AI recognises the specific weakness and can target those letter pairs.

### Hint Escalation System

The hint level escalates with each consecutive wrong answer:

| Hint Level | What the Child Sees |
|---|---|
| 0 | No hint |
| 1 | Relevant emoji (e.g. 🐱 for CAT) |
| 2 | Text hint (e.g. "It says meow!") |
| 3 | Letter-by-letter breakdown (e.g. C - A - T) |

A correct answer reduces the hint level by 1.

---

## 🎤 Voice User Interface (VUI) — Bonus Feature

The VUI is implemented in `voice_system.py` using:

- **`speech_recognition`** — Google STT (falls back to CMU Sphinx offline)
- **`pyttsx3`** — Text-to-speech for narrating questions and feedback
- **`pyaudio`** — Low-level microphone input

### Flow

```
Child taps 🎤 button
        ↓
voice_system.start_listen() → background thread
        ↓
Microphone captures audio (up to 8 seconds)
        ↓
Google STT converts audio to text
        ↓
validate_answer() fuzzy-matches spoken text to choices
        ↓
Submit answer → AI processes → feedback spoken back via pyttsx3
```

### Graceful Degradation

If `speech_recognition`, `pyaudio`, or a microphone is unavailable, the VUI is **silently disabled** and the game runs normally with touch/click input only. No crash occurs.

### Fuzzy Matching

`validate_answer()` uses:
- Exact match
- Substring match (handles "the letter A" → "A")
- Phonetic aliases (e.g. "ay" → A, "bee" → B)
- Levenshtein distance ≤ 1 for short words

---

## 🖥️ Screens & Navigation

```
WELCOME SCREEN
    ↓ (tap START)
INSTRUCTION SCREEN  (3 steps with TTS)
    ↓ (tap LET'S PLAY)
MIC TEST SCREEN  (calibrate or skip)
    ↓
GAMEPLAY SCREEN  ←──────────────────────────────┐
    │  answer correct × 3 streak                │
    ↓                                           │
LEVEL UP SCREEN  (3 sec animation)              │
    ↓                                           │
GAMEPLAY SCREEN  ────────────────────────────────┘
    │  timer reaches 0
    ↓
SUMMARY SCREEN  (score, stars, performance)
    ↓ (Play Again / Exit)
WELCOME SCREEN  OR  EXIT
```

---

## 🗂️ File Structure

```
LiteracyGame/
├── main.py             ← Entry point: dependency check, launch
├── game.py             ← Game state machine: all 7 screens
├── ai_logic.py         ← Adaptive AI engine (difficulty, hints, remediation)
├── audio_manager.py    ← pygame.mixer + pyttsx3 TTS sound system
├── voice_system.py     ← VUI: speech_recognition + pyaudio (bonus)
├── ui_manager.py       ← Drawing helpers, animations, particles, buttons
├── requirements.txt    ← pip dependencies
├── README.md           ← This file
└── assets/
    ├── images/         ← Optional: custom .png images for vocabulary cards
    ├── sounds/         ← Optional: click.wav, correct.wav, etc.
    └── fonts/          ← Optional: .ttf/.otf custom fonts
```

> **Note on Assets:** The game is fully functional *without* any asset files. Audio falls back to synthesised sine-wave tones, fonts fall back to system fonts, and all visuals are drawn procedurally with pygame.

---

## 🛠️ Installation

### Requirements

- Python **3.9** or higher
- Anaconda (recommended) or plain Python environment

### Step 1 — Install Dependencies

```bash
pip install pygame SpeechRecognition pyttsx3 pyaudio Pillow
```

or use the requirements file:

```bash
pip install -r requirements.txt
```

> **Windows note for pyaudio:** If `pip install pyaudio` fails, try:
> ```
> pip install pipwin
> pipwin install pyaudio
> ```
> Or download the wheel from https://www.lfd.uci.edu/~gohlke/pythonlibs/#pyaudio

> **macOS note:** `brew install portaudio` may be required before `pip install pyaudio`.

### Step 2 — Run the Game

```bash
python main.py
```

---

## 🎮 How to Play

1. **Welcome Screen** — tap **START** to begin.
2. **Instructions** — read 3 instruction slides (narrated aloud). Tap **NEXT**.
3. **Mic Test** — tap **Calibrate** then **Skip** (or just **Skip** to continue without voice).
4. **Gameplay** — a question appears at the top. Tap the correct answer button.
5. **Scoring** — earn up to 3 stars per question based on speed + accuracy.
6. **Voice Mode** — tap the 🎤 button and speak your answer aloud.
7. **Level Up** — 3 correct answers in a row advances you to the next level.
8. **End Screen** — when the timer reaches zero, your final score and star rating appear.
9. **Replay** — tap **PLAY AGAIN** to start fresh or **EXIT** to close.

---

## 🔊 Sound System Details

| Sound | Trigger | Implementation |
|---|---|---|
| Background Music | Game start | `pygame.mixer.music` |
| Click | Button tap | Synthesised 800 Hz tone |
| Correct Answer | Right answer | C-E-G chord |
| Wrong Answer | Wrong answer | Low 200 Hz tone |
| Celebrate | 3-star answer | Major chord arpeggio |
| Level Up | Level change | Rising chord |
| Timer Warning | Every 10s below 60s | 440 Hz ping |
| Game Over | Session end | Descending chord |
| TTS Narration | Questions & feedback | pyttsx3 (threaded) |

All synthesised sounds use `pygame.sndarray` so no `.wav` files are required.

---

## 📸 Screenshots

*(Add screenshots of each screen here for your eLearning submission.)*

| Screen | Description |
|---|---|
| Welcome | Animated floating letters, character row, START button |
| Instructions | 3-step illustrated guide with TTS narration |
| Mic Test | Pulsing microphone icon, calibration status |
| Gameplay | Question panel, 4 coloured answer buttons, HUD, particles |
| Level Up | Rotating stars, confetti burst, level name |
| Summary | Score stats, star rating, performance label |

---

## 🚀 Future Improvements

1. **Parent Dashboard** — session history, weak-area reports, per-child profiles
2. **Expanded Question Bank** — 200+ questions across 5 difficulty tiers
3. **Custom Asset Pack** — illustrated vocabulary cards and animated characters
4. **Offline TTS Engine** — Coqui TTS for better child-friendly voice quality
5. **Multi-language Support** — Bahasa Malaysia, Arabic
6. **Reinforcement Learning** — RL agent to optimise question sequencing beyond rule-based AI
7. **Gamification** — badge collection, weekly challenges, leaderboard
8. **Accessibility** — colourblind modes, larger font options, simplified mode

---

## 👥 Group Members

| Name | Student ID | Role |
|---|---|---|
| *(Member 1)* | *(ID)* | AI Logic & Game Engine |
| *(Member 2)* | *(ID)* | UI Design & Animation System |
| *(Member 3)* | *(ID)* | Audio Manager & TTS Integration |
| *(Member 4)* | *(ID)* | Voice System & VUI Bonus Feature |

---

*Prepared for CCC1243 Artificial Intelligence — School of Computing and Informatics, Albukhary International University.*
