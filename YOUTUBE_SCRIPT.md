# 🎬 YouTube Presentation Script
## "Adaptive AI-Driven Educational Game for Early Childhood Literacy"
## CCC1243 Artificial Intelligence — Albukhary International University

> **Total video length:** 5–10 minutes  
> **Format:** All members appear/speak. Show live game demo.

---

## ⏱️ TIMING GUIDE

| Segment | Speaker | Duration |
|---|---|---|
| Intro & Overview | Member 1 | ~1:00 |
| Technical Architecture | Member 2 | ~1:30 |
| Live Demo | Member 3 | ~2:30 |
| AI & VUI Explanation | Member 4 | ~2:00 |
| Scoring & Conclusion | Member 1 | ~1:00 |
| **TOTAL** | | **~8:00** |

---

## 🎤 SEGMENT 1 — Introduction (Member 1) ~1:00

> *[On camera, smiling, professional background or game on screen]*

"Hello everyone, my name is [Name], and I am here with my group members [Name], [Name], and [Name].

Today, we will be presenting our group project for CCC1243 Artificial Intelligence — **ABC Fun Learning**, an Adaptive AI-Driven Educational Game for Early Childhood Literacy, developed for the School of Computing and Informatics at Albukhary International University.

Our game targets **kindergarten children aged 4 to 6 years old**. The goal is to teach letters, vocabulary, and basic sentences through an intelligent, interactive game that **adapts to each child's learning performance in real time**.

Let's start with a technical overview."

---

## 🎤 SEGMENT 2 — Technical Architecture (Member 2) ~1:30

> *[Switch to screen share showing the file structure or architecture diagram]*

"I am [Name], and I will explain the technical architecture of our project.

Our project is built entirely in **Python**, using the **Pygame** framework for all graphics, animations, and game logic.

The project consists of **five core Python modules**:

1. **`main.py`** — The entry point. It checks for all required libraries, creates the asset directories, and launches the game.

2. **`game.py`** — The main game state machine. It manages all seven screens: Welcome, Instructions, Mic Test, Gameplay, Level Up, Summary, and Replay. It uses a `Screen` enum and a 60 FPS main loop.

3. **`ai_logic.py`** — This is the brain of the system. The `AdaptiveAI` class tracks performance, adjusts difficulty, detects mistake patterns, manages remediation question injection, and generates contextual hints.

4. **`audio_manager.py`** — Handles all sound. It loads `.wav` files from the assets folder, but if no files exist, it **synthesises sounds mathematically** using sine waves — so the game always has audio, even without any sound files.

5. **`voice_system.py`** — The bonus Voice User Interface. It captures microphone audio using `pyaudio`, converts speech to text using Google Speech Recognition, and validates answers using fuzzy matching — all running in a background thread so the game never freezes.

6. **`ui_manager.py`** — All visual drawing helpers: animated buttons, particle systems, background renderer, progress bars, and floating popups.

The game runs at **60 frames per second** and uses a **pygame event system** for asynchronous transitions between screens."

---

## 🎤 SEGMENT 3 — Live Demo (Member 3) ~2:30

> *[Full screen share of the running game. Commentate as you play.]*

"I am [Name], and I will now do a live demonstration of the game.

**[Show Welcome Screen]**
Here is the Welcome Screen. You can see animated floating letters in the background and our friendly animal characters at the bottom. When we click START…

**[Click START → Instructions Screen]**
…we see the Instruction Screen. The game narrates the instructions aloud using text-to-speech, making it easy for young children who cannot read yet. There are three instruction slides — let me click through them.

**[Navigate to Mic Test Screen]**
This is the Microphone Test Screen — part of our bonus Voice User Interface feature. The pulsing microphone icon shows the system is ready. We can calibrate for background noise, or simply click SKIP.

**[Click Skip → Gameplay Screen]**
Now we are in the main gameplay! You can see:
- The **countdown timer** at the top left — currently at 7 minutes.
- The **score** and **star count** in the centre of the HUD.
- The **accuracy percentage** on the right.
- The **question panel** in the middle — it asks 'Click the letter A'.
- Four large, colourful **answer buttons** below.

Let me answer correctly… [click correct answer] — watch the confetti particle burst and the score popup animate! You can also hear the correct sound and see the feedback message.

Now let me answer wrong twice to demonstrate the AI hint system… [click wrong twice] — after two wrong answers, you can see a **hint appears at the bottom**: the emoji first, then a text hint on the next wrong answer.

**[Show Level Up animation]**
After three correct answers in a row, watch this — a level-up animation plays with rotating stars and confetti. The game now advances to Level 2: Vocabulary!

**[Gameplay continues — show Level 2 vocabulary question]**
Level 2 asks 'Which picture shows an Apple?' — the emoji visual helps the child associate the word with the image.

**[End session → Summary Screen]**
When the timer runs out, the Summary Screen appears. It shows the total correct answers, wrong answers, accuracy percentage, star rating, and a performance label. The child is always encouraged — never punished.

From here they can tap **Play Again** to restart, or **Exit** to close the game."

---

## 🎤 SEGMENT 4 — AI & VUI Deep Dive (Member 4) ~2:00

> *[Camera or code on screen with key code snippets visible]*

"I am [Name], and I will explain the AI adaptation system and the Voice User Interface in more detail.

### Adaptive AI

Our `AdaptiveAI` class in `ai_logic.py` uses **three adaptive mechanisms**:

**First: Adaptive Difficulty.**
The AI maintains a `correct_streak` and `wrong_streak` counter. If the child answers 3 questions correctly in a row, `current_level` increases from 1 to 2, or 2 to 3. If the child answers 2 questions wrongly in a row, the level decreases. This ensures the game is always at the right difficulty — not too easy, not too hard.

**Second: Mistake Detection and Remediation.**
The AI stores a `mistake_counts` dictionary. Each time a specific question is answered wrong, its count increases. When the count reaches 2, a copy of that question is added to a remediation queue — and it becomes the **very next question the child sees**, labelled 'Let's try again!'. This directly targets weak areas.

**Third: Confusion Pattern Tracking.**
We maintain a list of common confusable pairs — such as the letters B and D, or P and Q. When a child answers B when the correct answer is D, the AI detects this confusion pair and increments a counter for it. This data can be used for targeted remediation.

**Hint Escalation** works in three tiers — emoji, then text, then letter-by-letter breakdown — escalating with each consecutive wrong answer, and dropping back down after a correct answer.

### Voice User Interface (Bonus Feature)

The VUI runs in `voice_system.py`. When the child taps the microphone button:

1. `voice.start_listen()` spawns a **background thread** — so the game never freezes.
2. `speech_recognition` captures audio from the microphone.
3. Google STT converts the audio to text. If internet is unavailable, CMU Sphinx is used offline.
4. `validate_answer()` performs **fuzzy matching** — it checks for exact match, substring match, phonetic aliases (like 'ay' for A or 'bee' for B), and Levenshtein edit distance for short words.
5. The result is posted back to the game via a `pygame.event`, and `pyttsx3` speaks the feedback aloud.

If the microphone is unavailable at any point, the system sets `available = False` and the VUI is silently disabled. The game continues normally with button clicks."

---

## 🎤 SEGMENT 5 — Scoring System & Conclusion (Member 1) ~1:00

> *[Back to camera or summary screen]*

"Let me explain the scoring system.

Points are awarded as follows: each correct answer gives **10 base points**, plus **5 points per star**. Stars — between 1 and 3 — are awarded based on response speed. A fast correct answer earns 3 stars; a slower one earns 1. This rewards confident, quick learners while still rewarding all correct answers.

Importantly, **wrong answers do not deduct points**. The scoring system is intentionally **non-punitive** — it celebrates success and encourages effort, in line with early childhood learning best practices.

At the end of the session, a 1 to 5 star rating is calculated from accuracy, and a performance label — Excellent, Good, Trying, or Needs Help — is shown with an encouragement message.

To summarise, **ABC Fun Learning** demonstrates:
- Real adaptive AI that responds to each child's unique learning pattern
- A fully functional voice interface for spoken interaction
- A polished, child-friendly visual design with animations, particles, and sound
- A complete 7-screen navigation flow with timer, scoring, and replay

Thank you for watching. Please like, comment, and feel free to reach out with any questions. Goodbye!"

---

## 📌 VIDEO PRODUCTION TIPS

- Record at **1080p** minimum. Use OBS Studio (free) for screen capture.
- Each member should be clearly visible or audible during their segment.
- Do a test run to ensure the game opens without errors before filming.
- Add your **university logo** and **group name** as a title card at the start.
- Upload to YouTube as **Unlisted** and paste the link into eLearning.
- Keep total video under **10 minutes** strictly.
- Add **captions/subtitles** for accessibility (YouTube auto-generates these).

---

*Script prepared for CCC1243 Artificial Intelligence — Albukhary International University.*
