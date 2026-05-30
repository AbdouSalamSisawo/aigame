"""
voice_system.py
===============
Voice User Interface (VUI) for the Literacy Game.

Implements:
  - Microphone capture via pyaudio / speech_recognition
  - Speech-to-text conversion (Google STT or offline CMU Sphinx)
  - Microphone test / calibration screen logic
  - Threaded listening so the game never freezes
  - Graceful fallback when microphone / internet is unavailable

BONUS FEATURE — worth up to 15 bonus marks.

Course: CCC1243 Artificial Intelligence
Project: Adaptive AI-Driven Educational Game for Early Childhood Literacy
"""

import threading
import time
import queue
from enum import Enum, auto

# ── Optional imports ─────────────────────────────────────────────────
try:
    import speech_recognition as sr
    SR_OK = True
except ImportError:
    SR_OK = False

try:
    import pyaudio
    PYAUDIO_OK = True
except ImportError:
    PYAUDIO_OK = False


# ─────────────────────────────────────────────
# ENUMS & CONSTANTS
# ─────────────────────────────────────────────

class VoiceState(Enum):
    IDLE        = auto()
    CALIBRATING = auto()
    LISTENING   = auto()
    PROCESSING  = auto()
    DONE        = auto()
    ERROR       = auto()


class VoiceResult:
    """Holds the outcome of a single voice capture attempt."""

    def __init__(self, success: bool, text: str = "",
                 error: str = "", state: VoiceState = VoiceState.DONE):
        self.success   = success
        self.text      = text.strip().upper()
        self.error     = error
        self.state     = state
        self.timestamp = time.time()

    def __repr__(self):
        return f"VoiceResult(success={self.success}, text={self.text!r})"


# ─────────────────────────────────────────────
# VOICE SYSTEM CLASS
# ─────────────────────────────────────────────

class VoiceSystem:
    """
    Threaded voice recognition system.

    Usage:
        vs = VoiceSystem()
        vs.start_listen(callback=my_fn)  # non-blocking
        # callback(VoiceResult) called when done

    Or blocking:
        result = vs.listen_once(timeout=5)
    """

    TIMEOUT_PHRASE   = 5    # seconds to wait for speech start
    TIMEOUT_AUDIO    = 8    # max seconds of active speech
    RETRIES          = 2    # auto-retry on failure before giving up

    def __init__(self):
        self.state          : VoiceState = VoiceState.IDLE
        self._recognizer    = None
        self._microphone    = None
        self._result_queue  : queue.Queue = queue.Queue()
        self._listen_thread : threading.Thread | None = None
        self._available     : bool = False
        self._noise_level   : float = 300.0  # ambient energy threshold
        self._status_msg    : str = "Not initialised"

        self._init()

    # ── Initialisation ───────────────────────────────────────────────

    def _init(self):
        if not SR_OK:
            self._status_msg = "speech_recognition not installed"
            self._available  = False
            return
        if not PYAUDIO_OK:
            self._status_msg = "pyaudio not installed"
            self._available  = False
            return
        try:
            self._recognizer = sr.Recognizer()
            self._recognizer.dynamic_energy_threshold = True
            self._recognizer.pause_threshold          = 0.8
            # Quick mic probe
            with sr.Microphone() as mic:
                pass
            self._microphone = sr.Microphone()
            self._available  = True
            self._status_msg = "Microphone ready ✅"
        except Exception as e:
            self._status_msg = f"Microphone unavailable: {e}"
            self._available  = False

    # ── Public API ───────────────────────────────────────────────────

    @property
    def available(self) -> bool:
        return self._available

    @property
    def status(self) -> str:
        return self._status_msg

    def calibrate(self, duration: float = 1.5) -> bool:
        """
        Calibrate to ambient noise.
        Returns True on success.
        Called from the Microphone Test Screen.
        """
        if not self._available:
            return False
        self.state = VoiceState.CALIBRATING
        try:
            with self._microphone as source:
                self._recognizer.adjust_for_ambient_noise(source, duration=duration)
                self._noise_level = self._recognizer.energy_threshold
            self.state       = VoiceState.IDLE
            self._status_msg = f"Calibrated (noise={self._noise_level:.0f}) ✅"
            return True
        except Exception as e:
            self.state       = VoiceState.ERROR
            self._status_msg = f"Calibration failed: {e}"
            return False

    def listen_once(self, timeout: float = None) -> VoiceResult:
        """
        Blocking listen.  Returns VoiceResult.
        Use start_listen() for non-blocking.
        """
        if not self._available:
            return VoiceResult(False, error="Microphone not available",
                               state=VoiceState.ERROR)

        t_phrase = timeout or self.TIMEOUT_PHRASE
        self.state = VoiceState.LISTENING

        for attempt in range(self.RETRIES + 1):
            try:
                with self._microphone as source:
                    audio = self._recognizer.listen(
                        source,
                        timeout=t_phrase,
                        phrase_time_limit=self.TIMEOUT_AUDIO
                    )
                self.state = VoiceState.PROCESSING
                text = self._recognizer.recognize_google(audio)
                self.state = VoiceState.DONE
                return VoiceResult(True, text=text)

            except sr.WaitTimeoutError:
                if attempt < self.RETRIES:
                    continue
                self.state = VoiceState.DONE
                return VoiceResult(False, error="No speech detected",
                                   state=VoiceState.DONE)

            except sr.UnknownValueError:
                if attempt < self.RETRIES:
                    continue
                self.state = VoiceState.DONE
                return VoiceResult(False,
                                   error="Could not understand. Please try again.",
                                   state=VoiceState.DONE)

            except sr.RequestError as e:
                # Google STT unavailable — try offline Sphinx
                try:
                    with self._microphone as source:
                        audio2 = self._recognizer.listen(source,
                                                         timeout=t_phrase,
                                                         phrase_time_limit=self.TIMEOUT_AUDIO)
                    text = self._recognizer.recognize_sphinx(audio2)
                    self.state = VoiceState.DONE
                    return VoiceResult(True, text=text)
                except Exception:
                    pass
                self.state = VoiceState.ERROR
                return VoiceResult(False, error=f"STT service error: {e}",
                                   state=VoiceState.ERROR)

            except Exception as e:
                self.state = VoiceState.ERROR
                return VoiceResult(False, error=str(e),
                                   state=VoiceState.ERROR)

        self.state = VoiceState.DONE
        return VoiceResult(False, error="Max retries reached",
                           state=VoiceState.DONE)

    def start_listen(self, callback):
        """
        Non-blocking listen.
        Spawns a daemon thread; calls callback(VoiceResult) when done.
        """
        if self._listen_thread and self._listen_thread.is_alive():
            return  # already listening

        def _worker():
            result = self.listen_once()
            callback(result)

        self._listen_thread = threading.Thread(target=_worker, daemon=True)
        self._listen_thread.start()

    def stop(self):
        """Best-effort stop (thread will finish its current listen naturally)."""
        self.state = VoiceState.IDLE

    def validate_answer(self, spoken_text: str, correct_answer: str) -> bool:
        """
        Fuzzy match between what the child said and the correct answer.
        Handles common speech-recognition mistakes.
        """
        spoken  = spoken_text.strip().upper()
        correct = correct_answer.strip().upper()

        # Exact match
        if spoken == correct:
            return True

        # The spoken text CONTAINS the answer
        if correct in spoken:
            return True

        # Single-letter: check first character or phonetics
        if len(correct) == 1:
            if spoken.startswith(correct):
                return True
            # Phonetic aliases (e.g. "ay" → A, "bee" → B)
            phonetics = {
                "A": ["AY", "EI"], "B": ["BEE", "BE"],
                "C": ["SEE", "CE"], "D": ["DEE", "DE"],
                "E": ["EE"],        "F": ["EF", "EFF"],
                "G": ["GEE", "JEE"],"H": ["AITCH", "HAITCH"],
            }
            alts = phonetics.get(correct, [])
            if spoken in alts or any(spoken.startswith(a) for a in alts):
                return True

        # Levenshtein distance for short words
        if len(correct) <= 5:
            dist = _levenshtein(spoken, correct)
            if dist <= 1:
                return True

        return False

    def get_state_label(self) -> str:
        labels = {
            VoiceState.IDLE:        "Ready",
            VoiceState.CALIBRATING: "Calibrating...",
            VoiceState.LISTENING:   "Listening... 🎤",
            VoiceState.PROCESSING:  "Processing...",
            VoiceState.DONE:        "Done",
            VoiceState.ERROR:       "Error",
        }
        return labels.get(self.state, "Unknown")


# ─────────────────────────────────────────────
# HELPERS
# ─────────────────────────────────────────────

def _levenshtein(s1: str, s2: str) -> int:
    """Compute edit distance between two strings."""
    if len(s1) < len(s2):
        return _levenshtein(s2, s1)
    if not s2:
        return len(s1)
    prev = list(range(len(s2) + 1))
    for i, c1 in enumerate(s1):
        curr = [i + 1]
        for j, c2 in enumerate(s2):
            ins  = prev[j + 1] + 1
            del_ = curr[j]     + 1
            sub  = prev[j]     + (c1 != c2)
            curr.append(min(ins, del_, sub))
        prev = curr
    return prev[-1]
