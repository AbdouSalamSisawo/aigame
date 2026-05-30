"""
ai_logic.py
===========
Adaptive AI Engine for the Literacy Learning Game.

Implements:
  - Adaptive difficulty adjustment based on child performance
  - Mistake pattern detection and targeted remediation
  - Intelligent hint generation
  - Progress tracking and analytics
  - Question bank with difficulty tiers

Course: CCC1243 Artificial Intelligence
Project: Adaptive AI-Driven Educational Game for Early Childhood Literacy
Institution: Albukhary International University
"""

import random
import time
from collections import defaultdict, deque


# ─────────────────────────────────────────────
# QUESTION BANK
# ─────────────────────────────────────────────

QUESTION_BANK = {
    # ── LEVEL 1: Easy ──────────────────────────────────────────────
    1: [
        {
            "id": "L1_A", "type": "letter_id",
            "question": "Click the letter  A",
            "answer": "A",
            "choices": ["A", "B", "C", "D"],
            "hint": "It looks like a pointy mountain! ▲",
            "emoji": "🅰️",
            "voice_prompt": "Can you find the letter A?"
        },
        {
            "id": "L1_B", "type": "letter_id",
            "question": "Click the letter  B",
            "answer": "B",
            "choices": ["B", "D", "P", "R"],
            "hint": "It has two bumps on the right side!",
            "emoji": "🐝",
            "voice_prompt": "Find the letter B for Bee!"
        },
        {
            "id": "L1_C", "type": "letter_id",
            "question": "Click the letter  C",
            "answer": "C",
            "choices": ["C", "G", "O", "Q"],
            "hint": "It looks like a half circle opening to the right!",
            "emoji": "🐱",
            "voice_prompt": "Find the letter C for Cat!"
        },
        {
            "id": "L1_D", "type": "letter_id",
            "question": "Click the letter  D",
            "answer": "D",
            "choices": ["D", "B", "P", "Q"],
            "hint": "It has one big bump on the right!",
            "emoji": "🐶",
            "voice_prompt": "Find the letter D for Dog!"
        },
        {
            "id": "L1_E", "type": "letter_id",
            "question": "Click the letter  E",
            "answer": "E",
            "choices": ["E", "F", "L", "T"],
            "hint": "It has three lines sticking out to the right!",
            "emoji": "🐘",
            "voice_prompt": "Find the letter E for Elephant!"
        },
        {
            "id": "L1_F", "type": "letter_id",
            "question": "Click the letter  F",
            "answer": "F",
            "choices": ["F", "E", "P", "T"],
            "hint": "It looks like E but without the bottom line!",
            "emoji": "🐸",
            "voice_prompt": "Find the letter F for Frog!"
        },
        {
            "id": "L1_G", "type": "letter_id",
            "question": "Click the letter  G",
            "answer": "G",
            "choices": ["G", "C", "O", "Q"],
            "hint": "It looks like C with a little shelf inside!",
            "emoji": "🦒",
            "voice_prompt": "Find the letter G for Giraffe!"
        },
        {
            "id": "L1_H", "type": "letter_id",
            "question": "Click the letter  H",
            "answer": "H",
            "choices": ["H", "M", "N", "K"],
            "hint": "Two tall sticks with a bridge between them!",
            "emoji": "🐴",
            "voice_prompt": "Find the letter H for Horse!"
        },
    ],

    # ── LEVEL 2: Medium ─────────────────────────────────────────────
    2: [
        {
            "id": "L2_apple", "type": "vocab_image",
            "question": "Which picture shows an  Apple?",
            "answer": "apple",
            "choices": ["apple", "banana", "cat", "dog"],
            "hint": "It is red and round! 🍎",
            "emoji": "🍎",
            "voice_prompt": "Which one is an Apple?"
        },
        {
            "id": "L2_ball", "type": "vocab_image",
            "question": "Which picture shows a  Ball?",
            "answer": "ball",
            "choices": ["ball", "book", "bus", "bird"],
            "hint": "You can bounce it! ⚽",
            "emoji": "⚽",
            "voice_prompt": "Which one is a Ball?"
        },
        {
            "id": "L2_cat", "type": "vocab_image",
            "question": "Which picture shows a  Cat?",
            "answer": "cat",
            "choices": ["cat", "cow", "car", "cup"],
            "hint": "It says meow! 🐱",
            "emoji": "🐱",
            "voice_prompt": "Which one is a Cat?"
        },
        {
            "id": "L2_dog", "type": "vocab_image",
            "question": "Which picture shows a  Dog?",
            "answer": "dog",
            "choices": ["dog", "duck", "door", "doll"],
            "hint": "It says woof! 🐶",
            "emoji": "🐶",
            "voice_prompt": "Which one is a Dog?"
        },
        {
            "id": "L2_sun", "type": "vocab_image",
            "question": "Which picture shows the  Sun?",
            "answer": "sun",
            "choices": ["sun", "star", "snow", "ship"],
            "hint": "It shines bright in the sky! ☀️",
            "emoji": "☀️",
            "voice_prompt": "Which one is the Sun?"
        },
        {
            "id": "L2_fish", "type": "vocab_image",
            "question": "Which picture shows a  Fish?",
            "answer": "fish",
            "choices": ["fish", "frog", "fox", "fan"],
            "hint": "It lives in the water! 🐠",
            "emoji": "🐠",
            "voice_prompt": "Which one is a Fish?"
        },
        {
            "id": "L2_tree", "type": "vocab_image",
            "question": "Which picture shows a  Tree?",
            "answer": "tree",
            "choices": ["tree", "truck", "train", "tent"],
            "hint": "Birds build nests in it! 🌳",
            "emoji": "🌳",
            "voice_prompt": "Which one is a Tree?"
        },
        {
            "id": "L2_moon", "type": "vocab_image",
            "question": "Which picture shows the  Moon?",
            "answer": "moon",
            "choices": ["moon", "mountain", "mouse", "milk"],
            "hint": "It comes out at night! 🌙",
            "emoji": "🌙",
            "voice_prompt": "Which one is the Moon?"
        },
    ],

    # ── LEVEL 3: Smart Challenge ─────────────────────────────────────
    3: [
        {
            "id": "L3_cat_spell", "type": "spelling",
            "question": "Spell the word:  CAT",
            "answer": "CAT",
            "choices": ["CAT", "COT", "CUT", "BAT"],
            "hint": "C - A - T  🐱",
            "emoji": "🐱",
            "voice_prompt": "Can you spell the word CAT?"
        },
        {
            "id": "L3_dog_spell", "type": "spelling",
            "question": "Spell the word:  DOG",
            "answer": "DOG",
            "choices": ["DOG", "LOG", "FOG", "DOT"],
            "hint": "D - O - G  🐶",
            "emoji": "🐶",
            "voice_prompt": "Can you spell the word DOG?"
        },
        {
            "id": "L3_sun_spell", "type": "spelling",
            "question": "Spell the word:  SUN",
            "answer": "SUN",
            "choices": ["SUN", "FUN", "BUN", "GUN"],
            "hint": "S - U - N  ☀️",
            "emoji": "☀️",
            "voice_prompt": "Can you spell the word SUN?"
        },
        {
            "id": "L3_hat_spell", "type": "spelling",
            "question": "Spell the word:  HAT",
            "answer": "HAT",
            "choices": ["HAT", "BAT", "RAT", "MAT"],
            "hint": "H - A - T  🎩",
            "emoji": "🎩",
            "voice_prompt": "Can you spell the word HAT?"
        },
        {
            "id": "L3_red_spell", "type": "spelling",
            "question": "Spell the word:  RED",
            "answer": "RED",
            "choices": ["RED", "BED", "FED", "LED"],
            "hint": "R - E - D  🔴",
            "emoji": "🔴",
            "voice_prompt": "Can you spell the word RED?"
        },
        {
            "id": "L3_big_small", "type": "sentence",
            "question": "The elephant is ___",
            "answer": "BIG",
            "choices": ["BIG", "SMALL", "FAST", "COLD"],
            "hint": "Elephants are very large animals! 🐘",
            "emoji": "🐘",
            "voice_prompt": "Is the elephant big or small?"
        },
        {
            "id": "L3_fish_swim", "type": "sentence",
            "question": "The fish can ___",
            "answer": "SWIM",
            "choices": ["SWIM", "FLY", "RUN", "BARK"],
            "hint": "Fish move through water! 🐠",
            "emoji": "🐠",
            "voice_prompt": "What can a fish do?"
        },
        {
            "id": "L3_bird_fly", "type": "sentence",
            "question": "The bird can ___",
            "answer": "FLY",
            "choices": ["FLY", "SWIM", "BARK", "MEOW"],
            "hint": "Birds have wings! 🐦",
            "emoji": "🐦",
            "voice_prompt": "What can a bird do?"
        },
    ],
}

# Confusable pairs — used for targeted remediation
CONFUSABLE_PAIRS = [
    {"B", "D"}, {"B", "P"}, {"D", "Q"}, {"P", "Q"},
    {"M", "N"}, {"U", "V"}, {"C", "G"}, {"E", "F"},
    {"cat", "bat"}, {"dog", "log"}, {"sun", "fun"},
]


# ─────────────────────────────────────────────
# AI ENGINE
# ─────────────────────────────────────────────

class AdaptiveAI:
    """
    Core adaptive intelligence engine.

    Uses a rule-based + statistical approach to:
      1. Track per-question mistake counts
      2. Detect confused letter/word pairs
      3. Adjust difficulty (level) up or down
      4. Decide when/how to inject hints
      5. Generate targeted remediation questions
    """

    # Thresholds for difficulty adjustment
    PROMOTE_STREAK      = 3   # correct in a row → consider level up
    DEMOTE_STREAK       = 2   # wrong in a row   → consider level down
    REMEDIATION_TRIGGER = 2   # same mistake N times → inject remediation
    HINT_AFTER_WRONG    = 1   # show hint after this many consecutive wrongs

    def __init__(self):
        self.reset()

    # ── Public API ───────────────────────────────────────────────────

    def reset(self):
        """Reset all tracking for a fresh game session."""
        self.current_level        = 1          # 1 Easy | 2 Medium | 3 Smart
        self.correct_streak       = 0
        self.wrong_streak         = 0
        self.total_correct        = 0
        self.total_wrong          = 0
        self.total_questions      = 0

        # {question_id: wrong_count}
        self.mistake_counts       = defaultdict(int)
        # {question_id: [True/False, ...]} last 5 attempts
        self.answer_history       = defaultdict(lambda: deque(maxlen=5))
        # track which confusable pairs are problematic
        self.confused_pairs       = defaultdict(int)

        # Queue of remediation questions to inject
        self._remediation_queue   = deque()

        # Timing
        self.session_start        = time.time()
        self.question_start       = time.time()
        self.avg_response_time    = 5.0        # seconds

        # Hint level: 0=none, 1=emoji, 2=text hint, 3=letter-by-letter
        self.hint_level           = 0

    @property
    def accuracy(self) -> float:
        if self.total_questions == 0:
            return 0.0
        return self.total_correct / self.total_questions

    @property
    def performance_label(self) -> str:
        acc = self.accuracy
        if acc >= 0.85:
            return "Excellent"
        elif acc >= 0.65:
            return "Good"
        elif acc >= 0.45:
            return "Trying"
        else:
            return "Needs Help"

    def get_next_question(self) -> dict:
        """
        Return the next question.
        Priority: remediation queue → random from current level bank.
        """
        self.question_start = time.time()

        if self._remediation_queue:
            q = self._remediation_queue.popleft()
            q = dict(q)  # copy so we can annotate
            q["is_remediation"] = True
            return q

        bank = QUESTION_BANK.get(self.current_level, QUESTION_BANK[1])
        q    = dict(random.choice(bank))
        q["is_remediation"] = False

        # Shuffle choices so answer isn't always first
        choices = q["choices"][:]
        random.shuffle(choices)
        q["choices"] = choices

        return q

    def record_answer(self, question: dict, chosen: str) -> dict:
        """
        Process the child's answer and return an AI response dict:
          {
            correct: bool,
            feedback: str,
            emoji: str,
            hint: str | None,
            level_changed: bool,
            new_level: int,
            stars_earned: int,
          }
        """
        qid     = question["id"]
        correct = chosen.strip().upper() == question["answer"].strip().upper()
        elapsed = time.time() - self.question_start

        # Update running response-time average
        self.avg_response_time = 0.8 * self.avg_response_time + 0.2 * elapsed

        self.total_questions += 1
        self.answer_history[qid].append(correct)

        level_changed = False
        hint          = None

        if correct:
            self.correct_streak += 1
            self.wrong_streak    = 0
            self.total_correct  += 1
            self.hint_level      = max(0, self.hint_level - 1)
            feedback, emoji      = self._positive_feedback()
            stars_earned         = self._stars_for_speed(elapsed)
            level_changed        = self._maybe_promote()
        else:
            self.wrong_streak   += 1
            self.correct_streak  = 0
            self.total_wrong    += 1
            self.mistake_counts[qid] += 1
            feedback, emoji      = self._gentle_feedback()
            stars_earned         = 0
            self._track_confusion(question, chosen)
            self._maybe_queue_remediation(question)
            level_changed        = self._maybe_demote()

            # Escalate hint level
            self.hint_level = min(3, self.hint_level + 1)
            if self.hint_level >= self.HINT_AFTER_WRONG:
                hint = self._build_hint(question)

        return {
            "correct":       correct,
            "feedback":      feedback,
            "emoji":         emoji,
            "hint":          hint,
            "level_changed": level_changed,
            "new_level":     self.current_level,
            "stars_earned":  stars_earned,
        }

    def get_session_summary(self) -> dict:
        """Return end-of-session statistics."""
        duration = time.time() - self.session_start
        return {
            "total_questions": self.total_questions,
            "total_correct":   self.total_correct,
            "total_wrong":     self.total_wrong,
            "accuracy":        round(self.accuracy * 100, 1),
            "performance":     self.performance_label,
            "duration_sec":    round(duration),
            "final_level":     self.current_level,
            "top_mistakes":    self._top_mistakes(n=3),
            "confused_pairs":  self._top_confused(n=2),
        }

    def should_show_hint(self) -> bool:
        return self.wrong_streak >= self.HINT_AFTER_WRONG

    def get_encouragement(self) -> str:
        """Return a contextual encouragement string."""
        if self.wrong_streak >= 3:
            return random.choice([
                "You are doing great! Keep trying! 💪",
                "Almost there! You can do it! 🌟",
                "Don't give up! Every try makes you smarter! 🧠",
            ])
        elif self.correct_streak >= 3:
            return random.choice([
                "WOW! You are on fire! 🔥",
                "Amazing! You are so clever! 🌈",
                "Super star! Keep it up! ⭐",
            ])
        return random.choice([
            "You are doing great! 😊",
            "Keep going! 🎉",
            "Excellent effort! 👏",
        ])

    # ── Private helpers ──────────────────────────────────────────────

    def _maybe_promote(self) -> bool:
        if (self.correct_streak >= self.PROMOTE_STREAK
                and self.current_level < 3):
            self.current_level  += 1
            self.correct_streak  = 0
            return True
        return False

    def _maybe_demote(self) -> bool:
        if (self.wrong_streak >= self.DEMOTE_STREAK
                and self.current_level > 1):
            self.current_level -= 1
            self.wrong_streak   = 0
            return True
        return False

    def _maybe_queue_remediation(self, question: dict):
        qid = question["id"]
        if self.mistake_counts[qid] >= self.REMEDIATION_TRIGGER:
            # Clone question with shuffled choices as extra practice
            remediation       = dict(question)
            choices           = question["choices"][:]
            random.shuffle(choices)
            remediation["choices"]      = choices
            remediation["id"]           = qid + "_REM"
            remediation["question"]     = "Let's try again! " + question["question"]
            self._remediation_queue.append(remediation)

    def _track_confusion(self, question: dict, chosen: str):
        correct = question["answer"]
        pair    = frozenset({correct.upper(), chosen.upper()})
        for cp in CONFUSABLE_PAIRS:
            if pair == cp or pair.issubset({s.upper() for s in cp}):
                key = tuple(sorted(cp))
                self.confused_pairs[key] += 1

    def _build_hint(self, question: dict) -> str:
        lvl = self.hint_level
        if lvl == 1:
            return question.get("emoji", "💡")
        elif lvl == 2:
            return question.get("hint", "Look carefully! 👀")
        else:
            # letter-by-letter for spelling; full hint otherwise
            ans = question["answer"]
            if question.get("type") == "spelling":
                return "  ➜  " + "  -  ".join(list(ans))
            return question.get("hint", "The answer is: " + ans)

    def _stars_for_speed(self, elapsed: float) -> int:
        """Award 1–3 stars based on response speed."""
        if elapsed <= 4:
            return 3
        elif elapsed <= 8:
            return 2
        return 1

    def _positive_feedback(self):
        options = [
            ("Amazing job!", "🌟"),
            ("You are so smart!", "⭐"),
            ("Brilliant!", "🎉"),
            ("Fantastic!", "🏆"),
            ("Excellent!", "🥳"),
            ("WOW! Correct!", "🎊"),
            ("Super duper!", "🌈"),
        ]
        return random.choice(options)

    def _gentle_feedback(self):
        options = [
            ("Oops! Try again!", "😊"),
            ("Almost! You can do it!", "💪"),
            ("Not quite! Let's try!", "🌸"),
            ("Keep trying! You got this!", "🤗"),
        ]
        return random.choice(options)

    def _top_mistakes(self, n: int) -> list:
        sorted_m = sorted(self.mistake_counts.items(),
                          key=lambda x: x[1], reverse=True)
        return sorted_m[:n]

    def _top_confused(self, n: int) -> list:
        sorted_c = sorted(self.confused_pairs.items(),
                          key=lambda x: x[1], reverse=True)
        return sorted_c[:n]
