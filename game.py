"""
game.py
=======
Main Game State Machine.

Screens managed:
  1. WELCOME        – animated title + start button
  2. INSTRUCTIONS   – how to play (with TTS narration)
  3. MIC_TEST       – microphone calibration (VUI bonus)
  4. PLAYING        – main gameplay loop
  5. LEVEL_UP       – level transition animation
  6. SUMMARY        – end-of-session score + stars
  7. REPLAY         – play again / exit choice

Session timer: configurable 5–10 minutes (default 7 min).
All screens update at 60 FPS.

Course: CCC1243 Artificial Intelligence
Project: Adaptive AI-Driven Educational Game for Early Childhood Literacy
"""

import sys
import math
import random
import time
from enum import Enum, auto

try:
    import pygame
    PYGAME_OK = True
except ImportError:
    print("pygame is required.  Run:  pip install pygame")
    sys.exit(1)

from ai_logic     import AdaptiveAI, QUESTION_BANK
from audio_manager import AudioManager
from voice_system  import VoiceSystem, VoiceState
from ui_manager    import (
    Colors, FontManager, ParticleSystem, BackgroundRenderer,
    AnimatedButton, ScorePopup,
    draw_rounded_rect, draw_text_centered, draw_text,
    draw_timer_bar, draw_progress_bar, draw_star, render_emoji
)


# ─────────────────────────────────────────────
# CONSTANTS
# ─────────────────────────────────────────────

WINDOW_W      = 1024
WINDOW_H      = 680
FPS           = 60
SESSION_SECS  = 7 * 60   # 7-minute default (within 5–10 min requirement)
WARN_SECS     = 60        # timer turns red below this

LEVEL_NAMES   = {1: "⭐ EASY", 2: "🌟 MEDIUM", 3: "🏆 SMART CHALLENGE"}
LEVEL_COLORS  = {1: Colors.GREEN, 2: Colors.ORANGE, 3: Colors.PURPLE}

EMOJI_MAP = {
    "apple": "🍎", "banana": "🍌", "cat": "🐱", "dog": "🐶",
    "sun":   "☀️", "moon":  "🌙", "fish": "🐠", "tree": "🌳",
    "ball":  "⚽", "book":  "📚", "bus":  "🚌", "bird": "🐦",
    "cow":   "🐄", "car":   "🚗", "cup":  "☕", "duck": "🦆",
    "door":  "🚪", "doll":  "🪆", "star": "⭐", "snow": "❄️",
    "ship":  "🚢", "frog":  "🐸", "fox":  "🦊", "fan":  "💨",
    "truck": "🚛", "train": "🚂", "tent": "⛺", "mouse":"🐭",
    "milk":  "🥛", "mountain":"⛰️",
}


# ─────────────────────────────────────────────
# GAME STATE ENUM
# ─────────────────────────────────────────────

class Screen(Enum):
    WELCOME      = auto()
    INSTRUCTIONS = auto()
    MIC_TEST     = auto()
    PLAYING      = auto()
    LEVEL_UP     = auto()
    SUMMARY      = auto()
    REPLAY       = auto()


# ─────────────────────────────────────────────
# MAIN GAME CLASS
# ─────────────────────────────────────────────

class LiteracyGame:
    """Top-level game controller."""

    def __init__(self):
        pygame.init()
        pygame.display.set_caption("🌟 ABC Fun Learning — Adaptive AI Game 🌟")
        # Enable fullscreen mode
        self.screen  = pygame.display.set_mode((WINDOW_W, WINDOW_H), pygame.FULLSCREEN)
        self.clock   = pygame.time.Clock()

        # Sub-systems
        self.audio   = AudioManager()
        self.ai      = AdaptiveAI()
        self.voice   = VoiceSystem()
        self.fonts   = FontManager()
        self.bg      = BackgroundRenderer(WINDOW_W, WINDOW_H)
        self.ptcl    = ParticleSystem()

        # Font sizes
        self.f_huge   = self.fonts.get(90, bold=True)
        self.f_big    = self.fonts.get(58, bold=True)
        self.f_med    = self.fonts.get(38, bold=True)
        self.f_small  = self.fonts.get(28)
        self.f_tiny   = self.fonts.get(22)
        self.f_xsmall = self.fonts.get(18)
        self.f_emoji  = self.fonts.get(50)

        # Game state
        self.current_screen  = Screen.WELCOME
        self.score           = 0
        self.stars           = 0
        self.session_start   = 0.0
        self.paused          = False
        self.pause_start     = 0.0
        self.total_paused    = 0.0

        # Gameplay state
        self.current_q       = None
        self.feedback_text   = ""
        self.feedback_emoji  = ""
        self.feedback_color  = Colors.GREEN
        self.feedback_timer  = 0.0
        self.hint_text       = ""
        self.show_hint       = False
        self.answer_locked   = False
        self.popups: list[ScorePopup] = []
        self.btn_flash       = {}   # {choice: flash_timer}
        self.correct_answer  = None   # Track correct answer for highlighting
        self.show_answer     = False  # Show correct answer highlighting

        # Voice state
        self.voice_active    = False
        self.voice_status    = ""
        self.voice_anim_t    = 0.0

        # Level-up animation state
        self.level_up_t      = 0.0
        self.new_level       = 1
        self.old_level       = 1
        self.level_up_msg    = ""   # Cache encouragement msg (avoid flickering)

        # Summary state
        self.summary_data    = {}

        # UI layout cache
        self._choice_btns: list[AnimatedButton] = []
        self._build_choice_buttons(["A", "B", "C", "D"])

        # Welcome screen animation
        self._welcome_t       = 0.0
        self._floating_chars  = self._make_floating_chars()

        # Instruction step
        self._instr_step      = 0

        # Start background music
        self.audio.play_music()

    # ── Run loop ─────────────────────────────────────────────────────

    def run(self):
        while True:
            dt = self.clock.tick(FPS) / 1000.0
            self._handle_events()
            self._update(dt)
            self._draw()
            pygame.display.flip()

    # ── Event handling ───────────────────────────────────────────────

    def _handle_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self._quit()
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    if self.current_screen == Screen.PLAYING:
                        self._toggle_pause()
                    else:
                        self._quit()
                elif event.key == pygame.K_m:
                    muted = self.audio.toggle_mute()
                    self.feedback_text  = "🔇 Muted" if muted else "🔊 Sound On"
                    self.feedback_timer = 1.5
            elif event.type == pygame.MOUSEBUTTONDOWN:
                if event.button == 1:
                    self._handle_click(event.pos)

    def _handle_click(self, pos: tuple):
        self.audio.play_click()
        s = self.current_screen

        if s == Screen.WELCOME:
            self._on_welcome_click(pos)
        elif s == Screen.INSTRUCTIONS:
            self._on_instr_click(pos)
        elif s == Screen.MIC_TEST:
            self._on_mic_test_click(pos)
        elif s == Screen.PLAYING:
            if not self.paused:
                self._on_play_click(pos)
            else:
                self._on_pause_click(pos)
        elif s == Screen.LEVEL_UP:
            # Allow tapping to skip animation
            if self.level_up_t > 1.5:  # Only allow after initial animation
                self.current_screen = Screen.PLAYING
                self._load_next_question()
        elif s == Screen.SUMMARY:
            self._on_summary_click(pos)
        elif s == Screen.REPLAY:
            self._on_replay_click(pos)

    # ── Update ───────────────────────────────────────────────────────

    def _update(self, dt: float):
        mouse = pygame.mouse.get_pos()
        self.bg.update(dt)

        # Popups
        self.popups = [p for p in self.popups if p.alive]
        for p in self.popups:
            p.update()

        # Feedback timer
        if self.feedback_timer > 0:
            self.feedback_timer -= dt

        # Voice animation
        if self.voice_active:
            self.voice_anim_t += dt

        s = self.current_screen
        if s == Screen.WELCOME:
            self._welcome_t += dt
        elif s == Screen.PLAYING and not self.paused:
            self._update_game(dt, mouse)
        elif s == Screen.LEVEL_UP:
            self._update_level_up(dt)

        # Update choice buttons
        for btn in self._choice_btns:
            btn.update(mouse, dt)

    def _update_game(self, dt: float, mouse: tuple):
        # Check session timer
        elapsed  = time.time() - self.session_start - self.total_paused
        remaining = SESSION_SECS - elapsed

        if remaining <= 0:
            self._end_session()
            return

        if remaining <= WARN_SECS and int(remaining) % 10 == 0:
            self.audio.play_timer_warning()

        # Load first question if needed
        if self.current_q is None:
            self._load_next_question()

    # ── Draw dispatcher ──────────────────────────────────────────────

    def _draw(self):
        self.bg.draw(self.screen,
                     night_mode=(self.current_screen == Screen.SUMMARY))

        s = self.current_screen
        if s == Screen.WELCOME:
            self._draw_welcome()
        elif s == Screen.INSTRUCTIONS:
            self._draw_instructions()
        elif s == Screen.MIC_TEST:
            self._draw_mic_test()
        elif s == Screen.PLAYING:
            if self.paused:
                self._draw_pause()
            else:
                self._draw_gameplay()
        elif s == Screen.LEVEL_UP:
            self._draw_level_up()
        elif s == Screen.SUMMARY:
            self._draw_summary()
        elif s == Screen.REPLAY:
            self._draw_replay()

        # Overlay particles (always on top)
        for p in self.popups:
            p.draw(self.screen, self.f_med)

        # Mute hint (tiny)
        draw_text(self.screen, self.f_tiny, "M = Mute  |  ESC = Pause",
                  Colors.DARK_GRAY, 10, WINDOW_H - 24)

    # ═══════════════════════════════════════════
    # SCREEN: WELCOME
    # ═══════════════════════════════════════════

    def _draw_welcome(self):
        t = self._welcome_t
        cx, cy = WINDOW_W // 2, WINDOW_H // 2

        # Floating background letters
        for ch in self._floating_chars:
            x = int(ch["x"] + 30 * math.sin(t * ch["speed"] + ch["phase"]))
            y = int(ch["y"] + 20 * math.cos(t * ch["speed"] * 0.7 + ch["phase"]))
            alpha_surf = pygame.Surface((80, 80), pygame.SRCALPHA)
            alpha_surf.fill((0, 0, 0, 0))
            fs = self.fonts.get(56, bold=True).render(ch["char"], True,
                                                       (*ch["color"], 70))
            alpha_surf.blit(fs, (0, 0))
            self.screen.blit(alpha_surf, (x, y))

        # Title panel
        panel_w, panel_h = 680, 180
        panel_x = cx - panel_w // 2
        panel_y = cy - 200
        draw_rounded_rect(self.screen, (255, 255, 255, 180),
                          (panel_x, panel_y, panel_w, panel_h), 30)

        # Bouncing title
        bob = int(8 * math.sin(t * 2.5))
        draw_text_centered(self.screen, self.f_big,
                           "🌟 ABC Fun Learning 🌟",
                           Colors.PURPLE, cx, panel_y + 60 + bob, shadow=True)
        draw_text_centered(self.screen, self.f_med,
                           "Adaptive AI Reading Game",
                           Colors.BLUE, cx, panel_y + 130)

        # Characters row
        chars   = ["🐱", "🐶", "🐸", "🐘", "🦒"]
        total_w = len(chars) * 90
        start_x = cx - total_w // 2
        for i, ch in enumerate(chars):
            bob2 = int(10 * math.sin(t * 2 + i * 1.2))
            render_emoji(self.screen, self.f_emoji, ch,
                         start_x + i * 90 + 40, cy + bob2)

        # START button
        btn = AnimatedButton(
            (cx - 160, cy + 100, 320, 80), "▶  START",
            self.f_med, Colors.BTN_GREEN, 24)
        btn.update(pygame.mouse.get_pos(), 0)
        btn.draw(self.screen)
        self._welcome_start_btn = btn

        # EXIT button (top-right corner)
        exit_btn = AnimatedButton(
            (WINDOW_W - 100, 20, 80, 50), "🚪 EXIT",
            self.f_xsmall, Colors.BTN_RED, 14)
        exit_btn.update(pygame.mouse.get_pos(), 0)
        exit_btn.draw(self.screen)

        # VUI badge
        if self.voice.available:
            draw_rounded_rect(self.screen, Colors.CYAN,
                              (cx - 120, cy + 200, 240, 44), 22)
            draw_text_centered(self.screen, self.f_small,
                               "🎤 Voice Mode Available!",
                               Colors.BLACK, cx, cy + 222)

        # Institution text
        draw_text_centered(self.screen, self.f_tiny,
                           "CCC1243 AI  |  Albukhary International University",
                           Colors.DARK_GRAY, cx, WINDOW_H - 38)

    def _on_welcome_click(self, pos: tuple):
        cx, cy = WINDOW_W // 2, WINDOW_H // 2
        # Start button
        btn_rect = (cx - 160, cy + 100, 320, 80)
        x, y, w, h = btn_rect
        if x <= pos[0] <= x + w and y <= pos[1] <= y + h:
            self.current_screen = Screen.INSTRUCTIONS
            self._instr_step    = 0
            self.audio.speak("Welcome to ABC Fun Learning! Let me show you how to play.")
        # Exit button (small, top-right area)
        exit_rect = (WINDOW_W - 100, 20, 80, 50)
        ex, ey, ew, eh = exit_rect
        if ex <= pos[0] <= ex + ew and ey <= pos[1] <= ey + eh:
            self._quit()

    # ═══════════════════════════════════════════
    # SCREEN: INSTRUCTIONS
    # ═══════════════════════════════════════════

    INSTR_STEPS = [
        {
            "title": "How to Play! 🎮",
            "lines": [
                "👀  Look at the question at the top.",
                "👆  Tap the correct answer button.",
                "⭐  Earn stars for fast correct answers!",
                "🏆  Complete 3 levels to WIN!",
            ],
            "emoji": "🎯"
        },
        {
            "title": "Levels 🌈",
            "lines": [
                "⭐  Level 1 — Find the Letter  (EASY)",
                "🌟  Level 2 — Choose the Picture  (MEDIUM)",
                "🏆  Level 3 — Spell the Word  (HARD)",
                "📈  The game gets harder as you improve!",
            ],
            "emoji": "🌈"
        },
        {
            "title": "Voice Mode 🎤",
            "lines": [
                "🎤  You can also SPEAK your answer!",
                "📢  Say the letter or word out loud.",
                "🤖  The AI will listen and respond.",
                "✅  Press the MIC button to use voice.",
            ],
            "emoji": "🎤"
        },
    ]

    def _draw_instructions(self):
        cx, cy = WINDOW_W // 2, WINDOW_H // 2
        step   = self.INSTR_STEPS[self._instr_step]

        # Panel
        draw_rounded_rect(self.screen, (255, 255, 255, 220),
                          (cx - 400, 60, 800, 520), 28)

        # Title
        draw_text_centered(self.screen, self.f_big, step["title"],
                           Colors.PURPLE, cx, 135, shadow=True)

        # Big emoji
        render_emoji(self.screen, self.fonts.get(80), step["emoji"],
                     cx, 230)

        # Lines
        for i, line in enumerate(step["lines"]):
            draw_text_centered(self.screen, self.f_small, line,
                               Colors.DARK_GRAY, cx, 300 + i * 48)

        # Step indicator
        for i in range(len(self.INSTR_STEPS)):
            col = Colors.PURPLE if i == self._instr_step else Colors.LIGHT_GRAY
            pygame.draw.circle(self.screen, col,
                               (cx - 20 + i * 20, 535), 8)

        # Buttons
        if self._instr_step < len(self.INSTR_STEPS) - 1:
            label = "NEXT ➡"
        else:
            label = "LET'S PLAY! 🚀"

        btn_play = AnimatedButton(
            (cx - 160, 555, 320, 72), label,
            self.f_med, Colors.BTN_GREEN, 22)
        btn_play.update(pygame.mouse.get_pos(), 0)
        btn_play.draw(self.screen)
        self._instr_next_btn = (cx - 160, 555, 320, 72)

        if self._instr_step > 0:
            btn_back = AnimatedButton(
                (cx - 380, 555, 200, 72), "⬅ BACK",
                self.f_small, Colors.BTN_BLUE, 22)
            btn_back.update(pygame.mouse.get_pos(), 0)
            btn_back.draw(self.screen)
            self._instr_back_btn = (cx - 380, 555, 200, 72)

        # Exit button (top-right)
        exit_btn = AnimatedButton(
            (WINDOW_W - 100, 20, 80, 50), "🚪 EXIT",
            self.f_xsmall, Colors.BTN_RED, 14)
        exit_btn.update(pygame.mouse.get_pos(), 0)
        exit_btn.draw(self.screen)

    def _on_instr_click(self, pos: tuple):
        cx = WINDOW_W // 2
        # Next / Play
        x, y, w, h = (cx - 160, 555, 320, 72)
        if x <= pos[0] <= x + w and y <= pos[1] <= y + h:
            if self._instr_step < len(self.INSTR_STEPS) - 1:
                self._instr_step += 1
                self.audio.speak(self.INSTR_STEPS[self._instr_step]["title"])
            else:
                # Go to mic test if voice available
                if self.voice.available:
                    self.current_screen = Screen.MIC_TEST
                else:
                    self._start_game()
        # Back
        if self._instr_step > 0:
            bx, by, bw, bh = (cx - 380, 555, 200, 72)
            if bx <= pos[0] <= bx + bw and by <= pos[1] <= by + bh:
                self._instr_step -= 1
        # Exit
        ex, ey, ew, eh = (WINDOW_W - 100, 20, 80, 50)
        if ex <= pos[0] <= ex + ew and ey <= pos[1] <= ey + eh:
            self._quit()

    # ═══════════════════════════════════════════
    # SCREEN: MIC TEST
    # ═══════════════════════════════════════════

    def _draw_mic_test(self):
        cx, cy = WINDOW_W // 2, WINDOW_H // 2

        draw_rounded_rect(self.screen, (255, 255, 255, 210),
                          (cx - 380, 60, 760, 540), 28)

        draw_text_centered(self.screen, self.f_big,
                           "🎤 Microphone Test", Colors.BLUE, cx, 130,
                           shadow=True)

        # Animated mic icon
        pulse = 1.0 + 0.15 * math.sin(time.time() * 4)
        r     = int(60 * pulse)
        col   = Colors.GREEN if self.voice.available else Colors.RED
        pygame.draw.circle(self.screen, col, (cx, 270), r)
        draw_text_centered(self.screen, self.fonts.get(72), "🎤",
                           Colors.WHITE, cx, 270)

        # Status
        draw_text_centered(self.screen, self.f_med,
                           self.voice.status, Colors.DARK_GRAY, cx, 360)

        # Voice state label
        draw_text_centered(self.screen, self.f_small,
                           self.voice.get_state_label(), Colors.BLUE,
                           cx, 410)

        # Buttons
        btn_cal = AnimatedButton(
            (cx - 300, 445, 260, 70), "🔊 Calibrate",
            self.f_med, Colors.BTN_BLUE, 20)
        btn_cal.update(pygame.mouse.get_pos(), 0)
        btn_cal.draw(self.screen)

        btn_skip = AnimatedButton(
            (cx + 40, 445, 260, 70), "SKIP ➡",
            self.f_med, Colors.BTN_YELLOW, 20)
        btn_skip.update(pygame.mouse.get_pos(), 0)
        btn_skip.draw(self.screen)

        self._mic_cal_btn  = (cx - 300, 445, 260, 70)
        self._mic_skip_btn = (cx + 40,  445, 260, 70)

        draw_text_centered(self.screen, self.f_tiny,
                           "Calibration adjusts for background noise. Recommended!",
                           Colors.DARK_GRAY, cx, 535)

        # Exit button (top-right)
        exit_btn = AnimatedButton(
            (WINDOW_W - 100, 20, 80, 50), "🚪 EXIT",
            self.f_xsmall, Colors.BTN_RED, 14)
        exit_btn.update(pygame.mouse.get_pos(), 0)
        exit_btn.draw(self.screen)

    def _on_mic_test_click(self, pos: tuple):
        x, y, w, h = self._mic_cal_btn
        if x <= pos[0] <= x + w and y <= pos[1] <= y + h:
            self.audio.speak("Calibrating microphone. Please stay quiet.")
            def _do_cal():
                ok = self.voice.calibrate()
                if ok:
                    self.audio.speak("Microphone calibrated! Great!")
                else:
                    self.audio.speak("Calibration failed. We will try anyway.")
            import threading
            threading.Thread(target=_do_cal, daemon=True).start()

        x, y, w, h = self._mic_skip_btn
        if x <= pos[0] <= x + w and y <= pos[1] <= y + h:
            self._start_game()

        # Exit button
        ex, ey, ew, eh = (WINDOW_W - 100, 20, 80, 50)
        if ex <= pos[0] <= ex + ew and ey <= pos[1] <= ey + eh:
            self._quit()

    # ═══════════════════════════════════════════
    # GAMEPLAY SCREEN
    # ═══════════════════════════════════════════

    def _start_game(self):
        self.ai.reset()
        self.score        = 0
        self.stars        = 0
        self.session_start = time.time()
        self.total_paused  = 0.0
        self.current_q    = None
        self.feedback_text = ""
        self.current_screen = Screen.PLAYING
        self.audio.speak("Let's play! Good luck!")

    def _load_next_question(self):
        self.current_q    = self.ai.get_next_question()
        self.answer_locked = False
        self.feedback_text = ""
        self.hint_text     = ""
        self.show_hint     = False
        self.show_answer   = False   # Reset answer highlight
        self.correct_answer = None
        self._build_choice_buttons(self.current_q["choices"])
        # Narrate question
        self.audio.speak_question(self.current_q.get("voice_prompt", ""))

    def _build_choice_buttons(self, choices: list):
        """Lay out 4 answer buttons in a 2×2 grid."""
        self._choice_btns = []
        bw, bh   = 360, 100
        gap      = 20
        start_x  = WINDOW_W // 2 - bw - gap // 2
        start_y  = 360

        palette = Colors.BUTTON_PALETTE
        for i, choice in enumerate(choices):
            col = i % 2
            row = i // 2
            x   = start_x + col * (bw + gap)
            y   = start_y + row * (bh + gap)
            btn = AnimatedButton(
                (x, y, bw, bh), str(choice),
                self.f_med, palette[i % len(palette)], 22)
            self._choice_btns.append(btn)

    def _draw_gameplay(self):
        cx, cy = WINDOW_W // 2, WINDOW_H // 2

        # ── HUD (top bar) ────────────────────────────────────────────
        self._draw_hud()

        if self.current_q is None:
            return

        q = self.current_q

        # ── Question panel ───────────────────────────────────────────
        q_panel_y = 95
        draw_rounded_rect(self.screen, (255, 255, 255, 200),
                          (50, q_panel_y, WINDOW_W - 100, 130), 22)

        # Remediation badge
        if q.get("is_remediation"):
            draw_rounded_rect(self.screen, Colors.ORANGE,
                              (60, q_panel_y + 8, 190, 36), 18)
            draw_text_centered(self.screen, self.f_tiny,
                               "🔄 Extra Practice!", Colors.WHITE,
                               155, q_panel_y + 26)

        draw_text_centered(self.screen, self.f_med,
                           q["question"], Colors.DARK_GRAY,
                           cx, q_panel_y + 70)

        # Level badge
        lvl_col = LEVEL_COLORS.get(self.ai.current_level, Colors.BLUE)
        draw_rounded_rect(self.screen, lvl_col,
                          (WINDOW_W - 210, q_panel_y + 8, 150, 36), 18)
        draw_text_centered(self.screen, self.f_tiny,
                           LEVEL_NAMES.get(self.ai.current_level, ""),
                           Colors.WHITE, WINDOW_W - 135, q_panel_y + 26)

        # ── Emoji visual ─────────────────────────────────────────────
        emoji_y = 250
        big_font = self.fonts.get(90)
        render_emoji(self.screen, big_font,
                     q.get("emoji", "❓"), cx, emoji_y)

        # ── Choice buttons ───────────────────────────────────────────
        for i, btn in enumerate(self._choice_btns):
            choice_text = self.current_q["choices"][i]
            
            # Show correct answer with green border
            if self.show_answer and choice_text == self.correct_answer:
                draw_rounded_rect(self.screen, Colors.CORRECT,
                                  (btn.rect[0] - 3, btn.rect[1] - 3, 
                                   btn.rect[2] + 6, btn.rect[3] + 6), 
                                  btn.radius, border_color=Colors.CORRECT, 
                                  border_width=4)
            
            # Flash correct/wrong feedback
            flash = self.btn_flash.get(i, 0)
            if flash > 0:
                col = Colors.CORRECT if flash > 0 else Colors.WRONG
                draw_rounded_rect(self.screen, col,
                                  btn.rect, 22)
                self.btn_flash[i] -= 1
            btn.draw(self.screen)

        # ── Hint ─────────────────────────────────────────────────────
        if self.show_hint and self.hint_text:
            draw_rounded_rect(self.screen, Colors.HINT,
                              (cx - 320, 575, 640, 60), 20)
            draw_text_centered(self.screen, self.f_small,
                               f"💡 Hint: {self.hint_text}",
                               Colors.BLACK, cx, 605)

        # ── Voice button ─────────────────────────────────────────────
        self._draw_voice_btn()

        # ── Particles (confetti) ──────────────────────────────────────
        self.ptcl.update_and_draw(self.screen)

        # ── Feedback overlay ─────────────────────────────────────────
        if self.feedback_timer > 0:
            self._draw_feedback()

    def _draw_hud(self):
        """Top status bar: timer, score, stars, level progress."""
        h = 85
        draw_rounded_rect(self.screen, (30, 30, 80, 220),
                          (0, 0, WINDOW_W, h), 0)

        elapsed   = time.time() - self.session_start - self.total_paused
        remaining = max(0, SESSION_SECS - elapsed)

        # Timer
        mins = int(remaining) // 60
        secs = int(remaining) % 60
        timer_col = (Colors.TIMER_OK if remaining > WARN_SECS
                     else Colors.TIMER_WARN if remaining > 30
                     else Colors.TIMER_DANGER)
        draw_text(self.screen, self.f_med, f"⏱ {mins:02d}:{secs:02d}",
                  timer_col, 14, 14)

        # Timer bar
        draw_timer_bar(self.screen, 14, 60, 220, 14,
                       remaining, SESSION_SECS)

        # Score
        draw_text(self.screen, self.f_med, f"🏅 {self.score}",
                  Colors.YELLOW, WINDOW_W // 2 - 60, 14)

        # Stars
        draw_text(self.screen, self.f_med, f"⭐ {self.stars}",
                  Colors.YELLOW, WINDOW_W // 2 + 40, 14)

        # Streak indicator
        if self.ai.correct_streak >= 2:
            draw_text(self.screen, self.f_small,
                      f"🔥 x{self.ai.correct_streak} streak!",
                      Colors.ORANGE, WINDOW_W // 2 - 70, 48)

        # Accuracy
        acc = int(self.ai.accuracy * 100)
        draw_text(self.screen, self.f_small, f"Accuracy: {acc}%",
                  Colors.LIGHT_GRAY, WINDOW_W - 220, 14)

        # Pause hint
        draw_text(self.screen, self.f_tiny, "ESC = Pause",
                  Colors.LIGHT_GRAY, WINDOW_W - 140, 56)

    def _draw_voice_btn(self):
        """Animated microphone button with availability status."""
        r   = 30
        cx  = WINDOW_W - 55
        cy  = 570
        
        if self.voice.available:
            # Voice is available
            col = Colors.CYAN if not self.voice_active else Colors.ORANGE
            if self.voice_active:
                r += int(6 * math.sin(self.voice_anim_t * 10))
            pygame.draw.circle(self.screen, col, (cx, cy), r)
            pygame.draw.circle(self.screen, Colors.WHITE, (cx, cy), r, 3)
            render_emoji(self.screen, self.f_small, "🎤", cx, cy)
        else:
            # Voice unavailable - show disabled state
            pygame.draw.circle(self.screen, Colors.DARK_GRAY, (cx, cy), r)
            pygame.draw.circle(self.screen, Colors.LIGHT_GRAY, (cx, cy), r, 2)
            render_emoji(self.screen, self.f_small, "❌", cx, cy)
            # Show "Install Voice" hint
            try:
                hint_text = "Install: pip install SpeechRecognition"
                draw_text_centered(self.screen, self.f_tiny,
                                 hint_text, Colors.LIGHT_GRAY,
                                 cx, cy - 60)
            except:
                pass
        
        self._voice_btn_pos = (cx, cy, r)

    def _draw_feedback(self):
        """Semi-transparent animated feedback overlay."""
        alpha = min(1.0, self.feedback_timer / 0.3)
        panel_w, panel_h = 500, 120
        cx, cy = WINDOW_W // 2, 290

        surf = pygame.Surface((panel_w, panel_h), pygame.SRCALPHA)
        col  = (*self.feedback_color[:3], int(200 * alpha))
        pygame.draw.rect(surf, col, (0, 0, panel_w, panel_h), border_radius=24)
        self.screen.blit(surf, (cx - panel_w // 2, cy - panel_h // 2))

        draw_text_centered(self.screen, self.f_big,
                           f"{self.feedback_emoji}  {self.feedback_text}",
                           Colors.WHITE, cx, cy, shadow=True)

    def _on_play_click(self, pos: tuple):
        # Voice button
        if self.voice.available and hasattr(self, '_voice_btn_pos'):
            vx, vy, vr = self._voice_btn_pos
            dist = math.hypot(pos[0] - vx, pos[1] - vy)
            if dist <= vr + 10:
                self._start_voice_listen()
                return

        if self.answer_locked or self.current_q is None:
            return

        # Check choice buttons
        for i, btn in enumerate(self._choice_btns):
            if btn.handle_click(pos):
                choice = self.current_q["choices"][i]
                self._submit_answer(choice, btn_index=i)
                break

    def _submit_answer(self, choice: str, btn_index: int = -1):
        self.answer_locked = True
        result = self.ai.record_answer(self.current_q, choice)
        
        # Store correct answer for highlighting
        self.correct_answer = self.current_q["answer"]
        self.show_answer = True

        if result["correct"]:
            pts = 10 + result["stars_earned"] * 5
            self.score += pts
            self.stars += result["stars_earned"]
            self.audio.play_correct()
            self.feedback_color = Colors.CORRECT
            # Confetti
            btn = self._choice_btns[btn_index] if btn_index >= 0 else None
            if btn:
                bx = btn.rect[0] + btn.rect[2] // 2
                by = btn.rect[1] + btn.rect[3] // 2
                self.ptcl.burst(bx, by, 50)
            if result["stars_earned"] == 3:
                self.audio.play_celebrate()
            # Score popup
            popup_x = WINDOW_W // 2 - 40
            self.popups.append(ScorePopup(
                popup_x, 310,
                f"+{pts} ⭐×{result['stars_earned']}",
                Colors.YELLOW))
        else:
            self.audio.play_wrong()
            self.feedback_color = Colors.WRONG

        self.feedback_text  = result["feedback"]
        self.feedback_emoji = result["emoji"]
        self.feedback_timer = 1.8

        if result.get("hint"):
            self.hint_text  = result["hint"]
            self.show_hint  = True
            self.audio.play_hint()

        self.audio.speak_feedback(result["feedback"])

        # Level change?
        if result["level_changed"]:
            self.old_level  = self.ai.current_level - (
                1 if result["new_level"] > (self.ai.current_level - 1) else -1)
            self.new_level  = result["new_level"]
            self.level_up_t = 0.0
            self.level_up_msg = self.ai.get_encouragement()   # Cache msg once
            # Delay then go to level-up screen
            pygame.time.set_timer(pygame.USEREVENT + 10, 1800, loops=1)
            self.audio.play_level_up()
        else:
            # Auto-advance after feedback
            pygame.time.set_timer(pygame.USEREVENT + 11, 1800, loops=1)

        # Register timer events
        for event in pygame.event.get(pygame.USEREVENT):
            pass  # flush

        # We use a custom approach: schedule next question via feedback_timer
        # (handled in _handle_events)

    def _on_pause_click(self, pos: tuple):
        cx, cy = WINDOW_W // 2, WINDOW_H // 2
        # Resume button (400 wide, 80 tall, centred)
        rx = cx - 200
        ry = cy + 20
        if rx <= pos[0] <= rx + 400 and ry <= pos[1] <= ry + 80:
            self._toggle_pause()
        # Exit button (180 wide, 60 tall)
        ex = cx + 150
        ey = cy + 120
        if ex <= pos[0] <= ex + 180 and ey <= pos[1] <= ey + 60:
            self._quit()

    def _toggle_pause(self):
        self.paused = not self.paused
        if self.paused:
            self.pause_start = time.time()
            self.audio.pause_music()
        else:
            self.total_paused += time.time() - self.pause_start
            self.audio.resume_music()

    def _draw_pause(self):
        # Dim overlay
        overlay = pygame.Surface((WINDOW_W, WINDOW_H), pygame.SRCALPHA)
        overlay.fill((0, 0, 50, 160))
        self.screen.blit(overlay, (0, 0))

        cx, cy = WINDOW_W // 2, WINDOW_H // 2
        draw_rounded_rect(self.screen, (30, 30, 80),
                          (cx - 280, cy - 160, 560, 320), 30)
        draw_text_centered(self.screen, self.f_big,
                           "⏸ PAUSED", Colors.YELLOW, cx, cy - 80,
                           shadow=True)
        draw_text_centered(self.screen, self.f_small,
                           f"Score: {self.score}  |  Stars: {self.stars} ⭐",
                           Colors.WHITE, cx, cy - 20)

        # Resume button
        btn = AnimatedButton(
            (cx - 200, cy + 20, 400, 80), "▶ RESUME",
            self.f_med, Colors.BTN_GREEN, 22)
        btn.update(pygame.mouse.get_pos(), 0)
        btn.draw(self.screen)

        # Exit button
        exit_btn = AnimatedButton(
            (cx + 150, cy + 120, 180, 60), "🚪 EXIT",
            self.f_small, Colors.BTN_RED, 18)
        exit_btn.update(pygame.mouse.get_pos(), 0)
        exit_btn.draw(self.screen)

        # Show hint
        draw_text_centered(self.screen, self.f_xsmall,
                           "Press ESC to resume  |  Press ESC again to exit",
                           Colors.LIGHT_GRAY, cx, cy + 200)

    # ── Auto-advance next question ────────────────────────────────────
    def _handle_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self._quit()
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    if self.current_screen == Screen.PLAYING:
                        self._toggle_pause()
                    else:
                        self._quit()
                elif event.key == pygame.K_m:
                    muted = self.audio.toggle_mute()
                    self.feedback_text  = "🔇 Muted" if muted else "🔊 Sound On"
                    self.feedback_timer = 1.5
            elif event.type == pygame.MOUSEBUTTONDOWN:
                if event.button == 1:
                    self._handle_click(event.pos)
            elif event.type == pygame.USEREVENT + 10:
                # Level-up transition
                self.current_screen = Screen.LEVEL_UP
                self.level_up_t     = 0.0
            elif event.type == pygame.USEREVENT + 11:
                # Next question
                if self.current_screen == Screen.PLAYING:
                    self._load_next_question()
            elif event.type == pygame.USEREVENT + 12:
                # Return from level-up to playing
                self.current_screen = Screen.PLAYING
                self._load_next_question()

    # ═══════════════════════════════════════════
    # SCREEN: LEVEL UP
    # ═══════════════════════════════════════════

    def _update_level_up(self, dt: float):
        self.level_up_t += dt
        if self.level_up_t > 3.0:
            pygame.time.set_timer(pygame.USEREVENT + 12, 100, loops=1)

    def _draw_level_up(self):
        cx, cy = WINDOW_W // 2, WINDOW_H // 2
        t      = self.level_up_t

        # Burst particles (early in animation)
        if t < 0.1:
            self.ptcl.burst(cx, cy, 80)
        self.ptcl.update_and_draw(self.screen)

        # Panel - scales in smoothly
        scale = min(1.0, t * 2.5)
        pw, ph = int(600 * scale), int(300 * scale)
        draw_rounded_rect(self.screen, Colors.PURPLE,
                          (cx - pw // 2, cy - ph // 2, pw, ph), 30)

        # Show content after scale threshold
        if scale > 0.8:
            lvl = self.ai.current_level
            draw_text_centered(self.screen, self.f_big,
                               "🎉 LEVEL UP! 🎉", Colors.YELLOW,
                               cx, cy - 50, shadow=True)
            draw_text_centered(self.screen, self.f_med,
                               LEVEL_NAMES.get(lvl, f"Level {lvl}"),
                               Colors.WHITE, cx, cy + 20)
            # Static encouragement (cached at level-up trigger)
            draw_text_centered(self.screen, self.f_small,
                               self.level_up_msg,
                               Colors.CYAN, cx, cy + 70)

        # Simple pulsing glow (no spinning stars)
        if scale > 0.8:
            pulse = 0.7 + 0.3 * math.sin(t * 3)
            glow_size = int(200 * pulse)
            try:
                # Faint outer ring that pulses
                pygame.draw.circle(self.screen, 
                                 (200, 100, 255, 30),
                                 (cx, cy), glow_size, 2)
            except (TypeError, ValueError):
                pass

        # "Tap to continue" hint (appears after 1.5 seconds)
        if t > 1.5 and scale > 0.95:
            alpha = int(200 * (0.5 + 0.5 * math.sin(t * 2)))
            draw_text_centered(self.screen, self.f_tiny,
                               "Tap to Continue ▶",
                               Colors.YELLOW, cx, cy + 130)

    # ═══════════════════════════════════════════
    # SCREEN: SUMMARY
    # ═══════════════════════════════════════════

    def _end_session(self):
        self.summary_data   = self.ai.get_session_summary()
        self.current_screen = Screen.SUMMARY
        self.audio.play_game_over()
        self.audio.speak(
            f"Great job! You answered {self.summary_data['total_correct']} "
            f"questions correctly! Your score is {self.score}!")
        self.ptcl.burst(WINDOW_W // 2, WINDOW_H // 2, 100)

    def _draw_summary(self):
        cx, cy = WINDOW_W // 2, WINDOW_H // 2
        d      = self.summary_data

        self.ptcl.update_and_draw(self.screen)

        # Panel
        draw_rounded_rect(self.screen, (20, 20, 60, 240),
                          (cx - 420, 40, 840, 560), 30)

        draw_text_centered(self.screen, self.f_big,
                           "🏆 GAME OVER! 🏆", Colors.YELLOW,
                           cx, 110, shadow=True)

        # Stats row
        stats = [
            ("✅ Correct",  str(d.get("total_correct", 0)), Colors.GREEN),
            ("❌ Wrong",    str(d.get("total_wrong",   0)), Colors.RED),
            ("🎯 Accuracy", f"{d.get('accuracy', 0)}%",    Colors.CYAN),
            ("⭐ Stars",    str(self.stars),                Colors.YELLOW),
        ]
        col_w = 200
        start = cx - col_w * 2 + col_w // 2
        for i, (label, val, col) in enumerate(stats):
            bx = start + i * col_w
            draw_rounded_rect(self.screen, col,
                              (bx - 80, 165, 160, 80), 18)
            draw_text_centered(self.screen, self.f_small, label,
                               Colors.WHITE, bx, 188)
            draw_text_centered(self.screen, self.f_med, val,
                               Colors.WHITE, bx, 225)

        # Score
        draw_text_centered(self.screen, self.f_big,
                           f"Total Score: {self.score} 🏅",
                           Colors.YELLOW, cx, 295, shadow=True)

        # Star rating
        star_count = min(5, max(1, int(d.get("accuracy", 50) / 20)))
        for i in range(5):
            col = Colors.YELLOW if i < star_count else Colors.LIGHT_GRAY
            draw_star(self.screen, cx - 120 + i * 60, 360, 22, col)

        # Performance label
        draw_text_centered(self.screen, self.f_med,
                           f"You are: {d.get('performance', 'Great')}!",
                           Colors.CYAN, cx, 415)

        # Encouragement
        enc = self.ai.get_encouragement()
        draw_text_centered(self.screen, self.f_small, enc,
                           Colors.WHITE, cx, 460)

        # Buttons
        btn_r = AnimatedButton(
            (cx - 360, 500, 320, 78), "🔄 PLAY AGAIN",
            self.f_med, Colors.BTN_GREEN, 22)
        btn_e = AnimatedButton(
            (cx + 40, 500, 320, 78), "❌ EXIT",
            self.f_med, Colors.BTN_RED, 22)
        mouse = pygame.mouse.get_pos()
        btn_r.update(mouse, 0)
        btn_e.update(mouse, 0)
        btn_r.draw(self.screen)
        btn_e.draw(self.screen)
        self._summary_replay_btn = (cx - 360, 500, 320, 78)
        self._summary_exit_btn   = (cx + 40,   500, 320, 78)

    def _on_summary_click(self, pos: tuple):
        x, y, w, h = self._summary_replay_btn
        if x <= pos[0] <= x + w and y <= pos[1] <= y + h:
            self._start_game()
        x, y, w, h = self._summary_exit_btn
        if x <= pos[0] <= x + w and y <= pos[1] <= y + h:
            self._quit()

    # ═══════════════════════════════════════════
    # SCREEN: REPLAY (standalone)
    # ═══════════════════════════════════════════

    def _draw_replay(self):
        self._draw_summary()

    def _on_replay_click(self, pos: tuple):
        self._on_summary_click(pos)

    # ═══════════════════════════════════════════
    # VOICE INTERACTION
    # ═══════════════════════════════════════════

    def _start_voice_listen(self):
        if self.voice_active or self.answer_locked:
            return
        self.voice_active  = True
        self.voice_anim_t  = 0.0
        self.voice_status  = "Listening... 🎤"
        self.audio.speak("Say your answer now!")

        def _on_result(result):
            self.voice_active = False
            if result.success:
                spoken = result.text
                # Try to match against choices
                for choice in self.current_q["choices"]:
                    if self.voice.validate_answer(spoken, choice):
                        pygame.event.post(pygame.event.Event(
                            pygame.USEREVENT + 20,
                            {"choice": choice}))
                        return
                # No match
                self.feedback_text  = f"I heard: {spoken}. Try again!"
                self.feedback_emoji = "🤔"
                self.feedback_color = Colors.ORANGE
                self.feedback_timer = 2.0
                self.audio.speak("I could not match your answer. Please tap a button.")
            else:
                self.feedback_text  = result.error or "Please try again!"
                self.feedback_emoji = "😅"
                self.feedback_color = Colors.ORANGE
                self.feedback_timer = 2.0

        self.voice.start_listen(callback=_on_result)

    def _handle_events(self):  # noqa: F811  (intentional override)
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self._quit()
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    if self.current_screen == Screen.PLAYING:
                        if self.paused:
                            # If paused, ESC quits
                            self._quit()
                        else:
                            # If playing, ESC pauses
                            self._toggle_pause()
                    else:
                        # Any other screen: ESC quits
                        self._quit()
                elif event.key == pygame.K_m:
                    muted = self.audio.toggle_mute()
                    self.feedback_text  = "🔇 Muted" if muted else "🔊 Sound On"
                    self.feedback_timer = 1.5
            elif event.type == pygame.MOUSEBUTTONDOWN:
                if event.button == 1:
                    self._handle_click(event.pos)
            elif event.type == pygame.USEREVENT + 10:
                self.current_screen = Screen.LEVEL_UP
                self.level_up_t     = 0.0
            elif event.type == pygame.USEREVENT + 11:
                if self.current_screen == Screen.PLAYING:
                    self._load_next_question()
            elif event.type == pygame.USEREVENT + 12:
                self.current_screen = Screen.PLAYING
                self._load_next_question()
            elif event.type == pygame.USEREVENT + 20:
                # Voice answer match
                choice = event.dict.get("choice", "")
                if choice and self.current_q:
                    self._submit_answer(choice)

    # ─────────────────────────────────────────────
    # FLOATING CHARACTERS (welcome screen deco)
    # ─────────────────────────────────────────────

    def _make_floating_chars(self) -> list:
        letters = list("ABCDEFGHIJKLMNOPQRSTUVWXYZ")
        chars   = []
        pal     = [Colors.YELLOW, Colors.PINK, Colors.CYAN,
                   Colors.LIME,   Colors.ORANGE, Colors.PURPLE]
        for _ in range(22):
            chars.append({
                "char":  random.choice(letters),
                "x":     random.randint(20, WINDOW_W - 80),
                "y":     random.randint(20, WINDOW_H - 80),
                "speed": random.uniform(0.4, 1.2),
                "phase": random.uniform(0, 6.28),
                "color": random.choice(pal),
            })
        return chars

    # ─────────────────────────────────────────────
    # MISC
    # ─────────────────────────────────────────────

    def _quit(self):
        self.audio.shutdown()
        pygame.quit()
        sys.exit()
