"""
audio_manager.py
================
Sound & Music Manager for the Literacy Game.

Handles:
  - Background music (looping)
  - SFX: click, correct, wrong, celebration, timer warning, game-over
  - Volume control
  - Graceful fallback when audio files are missing
  - pyttsx3 TTS for narration (run in thread to avoid freezing)

Course: CCC1243 Artificial Intelligence
Project: Adaptive AI-Driven Educational Game for Early Childhood Literacy
"""

import os
import threading
import time

try:
    import pygame
    PYGAME_OK = True
except ImportError:
    PYGAME_OK = False

try:
    import pyttsx3
    TTS_OK = True
except ImportError:
    TTS_OK = False


# ─────────────────────────────────────────────
# SYNTHESISED SOUND GENERATORS (no files needed)
# ─────────────────────────────────────────────

def _make_tone(freq: int, duration_ms: int,
               volume: float = 0.4, sample_rate: int = 22050):
    """
    Generate a simple sine-wave tone and return a pygame.Sound object.
    Used as fallback when .wav/.mp3 files are absent.
    """
    if not PYGAME_OK:
        return None
    try:
        import numpy as np
        n_samples = int(sample_rate * duration_ms / 1000)
        t         = [i / sample_rate for i in range(n_samples)]
        wave      = [int(32767 * volume * __import__('math').sin(
                        2 * __import__('math').pi * freq * s)) for s in t]
        # Convert to bytes
        buf = bytes()
        for s in wave:
            s = max(-32768, min(32767, s))
            buf += s.to_bytes(2, byteorder='little', signed=True)
        sound = pygame.sndarray.make_sound(
            __import__('array').array('h',
                [max(-32768, min(32767,
                    int(32767 * volume *
                        __import__('math').sin(2 * __import__('math').pi * freq * i / sample_rate))))
                 for i in range(n_samples)]))
        return sound
    except Exception:
        return None


def _make_chord(freqs, duration_ms: int, volume: float = 0.3,
                sample_rate: int = 22050):
    """Generate a chord of multiple sine waves."""
    if not PYGAME_OK:
        return None
    try:
        import math, array as arr
        n_samples = int(sample_rate * duration_ms / 1000)
        wave_arr  = arr.array('h', [0] * n_samples)
        per_vol   = volume / len(freqs)
        for freq in freqs:
            for i in range(n_samples):
                wave_arr[i] = max(-32768, min(32767,
                    wave_arr[i] + int(32767 * per_vol *
                        math.sin(2 * math.pi * freq * i / sample_rate))))
        return pygame.sndarray.make_sound(wave_arr)
    except Exception:
        return None


# ─────────────────────────────────────────────
# AUDIO MANAGER CLASS
# ─────────────────────────────────────────────

class AudioManager:
    """
    Central audio controller.

    Usage:
        audio = AudioManager()
        audio.play_correct()
        audio.speak("Great job!")
    """

    SOUND_DIR = os.path.join(os.path.dirname(__file__), "assets", "sounds")

    def __init__(self, master_volume: float = 0.7):
        self._ready       = False
        self._tts_engine  = None
        self._tts_lock    = threading.Lock()
        self._sfx         = {}
        self._music_path  = None
        self._master_vol  = master_volume
        self._muted       = False

        self._init_mixer()
        self._init_tts()
        self._load_or_synthesise_sounds()

    # ── Initialisation ───────────────────────────────────────────────

    def _init_mixer(self):
        if not PYGAME_OK:
            return
        try:
            if not pygame.get_init():
                pygame.init()
            pygame.mixer.pre_init(22050, -16, 1, 512)
            if not pygame.mixer.get_init():
                pygame.mixer.init(22050, -16, 1, 512)
            self._ready = True
        except Exception as e:
            print(f"[AudioManager] Mixer init failed: {e}")

    def _init_tts(self):
        if not TTS_OK:
            return
        try:
            engine = pyttsx3.init()
            engine.setProperty('rate', 140)    # child-friendly slow rate
            engine.setProperty('volume', 0.9)
            # Prefer a female voice if available
            voices = engine.getProperty('voices')
            for v in voices:
                if 'female' in v.name.lower() or 'zira' in v.name.lower():
                    engine.setProperty('voice', v.id)
                    break
            self._tts_engine = engine
        except Exception as e:
            print(f"[AudioManager] TTS init failed: {e}")

    def _load_or_synthesise_sounds(self):
        """Try to load real .wav files; fall back to synthesised tones."""
        if not self._ready:
            return

        file_map = {
            "click":       ("click.wav",       lambda: _make_tone(800,  80,  0.3)),
            "correct":     ("correct.wav",      lambda: _make_chord([523, 659, 784], 500, 0.35)),
            "wrong":       ("wrong.wav",        lambda: _make_tone(200,  300, 0.3)),
            "celebrate":   ("celebrate.wav",    lambda: _make_chord([523, 659, 784, 1047], 800, 0.4)),
            "level_up":    ("level_up.wav",     lambda: _make_chord([392, 523, 659, 784, 1047], 1000, 0.4)),
            "timer_warn":  ("timer_warn.wav",   lambda: _make_tone(440,  200, 0.4)),
            "game_over":   ("game_over.wav",    lambda: _make_chord([262, 196, 165], 1200, 0.35)),
            "hint":        ("hint.wav",         lambda: _make_tone(660,  150, 0.3)),
        }

        for key, (filename, synth_fn) in file_map.items():
            fpath = os.path.join(self.SOUND_DIR, filename)
            snd   = None
            if os.path.isfile(fpath):
                try:
                    snd = pygame.mixer.Sound(fpath)
                except Exception:
                    pass
            if snd is None:
                snd = synth_fn()
            if snd:
                snd.set_volume(self._master_vol)
            self._sfx[key] = snd

    # ── Public playback API ──────────────────────────────────────────

    def play(self, key: str):
        """Play a named SFX. Silent on error."""
        if self._muted or not self._ready:
            return
        snd = self._sfx.get(key)
        if snd:
            try:
                snd.play()
            except Exception:
                pass

    def play_correct(self):
        self.play("correct")

    def play_wrong(self):
        self.play("wrong")

    def play_click(self):
        self.play("click")

    def play_celebrate(self):
        self.play("celebrate")

    def play_level_up(self):
        self.play("level_up")

    def play_timer_warning(self):
        self.play("timer_warn")

    def play_game_over(self):
        self.play("game_over")

    def play_hint(self):
        self.play("hint")

    def play_music(self, filename: str = "background.mp3", loops: int = -1):
        """
        Start looping background music.
        Silently skips if the file does not exist.
        """
        if not self._ready or self._muted:
            return
        fpath = os.path.join(self.SOUND_DIR, filename)
        if not os.path.isfile(fpath):
            return
        try:
            pygame.mixer.music.load(fpath)
            pygame.mixer.music.set_volume(self._master_vol * 0.5)
            pygame.mixer.music.play(loops)
        except Exception as e:
            print(f"[AudioManager] Music load failed: {e}")

    def stop_music(self):
        if not self._ready:
            return
        try:
            pygame.mixer.music.stop()
        except Exception:
            pass

    def pause_music(self):
        if not self._ready:
            return
        try:
            pygame.mixer.music.pause()
        except Exception:
            pass

    def resume_music(self):
        if not self._ready:
            return
        try:
            pygame.mixer.music.unpause()
        except Exception:
            pass

    # ── TTS / Narration ──────────────────────────────────────────────

    def speak(self, text: str, block: bool = False):
        """
        Speak text via pyttsx3.
        Runs in a background thread by default to avoid freezing the game.
        """
        if not self._tts_engine or self._muted:
            return
        if block:
            self._do_speak(text)
        else:
            t = threading.Thread(target=self._do_speak, args=(text,), daemon=True)
            t.start()

    def _do_speak(self, text: str):
        with self._tts_lock:
            try:
                self._tts_engine.say(text)
                self._tts_engine.runAndWait()
            except Exception as e:
                print(f"[AudioManager] TTS speak failed: {e}")

    def speak_question(self, prompt: str):
        """Narrate a question prompt to the child."""
        self.speak(prompt)

    def speak_feedback(self, text: str):
        """Speak feedback text."""
        self.speak(text)

    # ── Volume / Mute ────────────────────────────────────────────────

    def set_volume(self, vol: float):
        """Set master volume 0.0–1.0."""
        self._master_vol = max(0.0, min(1.0, vol))
        for snd in self._sfx.values():
            if snd:
                snd.set_volume(self._master_vol)
        if self._ready:
            try:
                pygame.mixer.music.set_volume(self._master_vol * 0.5)
            except Exception:
                pass

    def toggle_mute(self) -> bool:
        """Toggle mute. Returns new mute state."""
        self._muted = not self._muted
        if self._muted:
            self.pause_music()
        else:
            self.resume_music()
        return self._muted

    @property
    def is_muted(self) -> bool:
        return self._muted

    # ── Cleanup ──────────────────────────────────────────────────────

    def shutdown(self):
        self.stop_music()
        if self._tts_engine:
            try:
                self._tts_engine.stop()
            except Exception:
                pass
