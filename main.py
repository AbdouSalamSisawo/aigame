"""
main.py
=======
Entry point for the Adaptive AI-Driven Educational Game for Early Childhood Literacy.

Usage:
    python main.py

Course: CCC1243 Artificial Intelligence
School of Computing and Informatics
Albukhary International University

Submission Date: 25th June 2026
"""

import sys
import os


# ─────────────────────────────────────────────
# DEPENDENCY CHECKER
# ─────────────────────────────────────────────

def check_dependencies():
    """Check required packages and print friendly install instructions."""
    missing = []

    packages = {
        "pygame":             "pip install pygame",
        "PIL":                "pip install Pillow",
    }
    optional = {
        "speech_recognition": "pip install SpeechRecognition",
        "pyttsx3":            "pip install pyttsx3",
        "pyaudio":            "pip install pyaudio",
    }

    for pkg, cmd in packages.items():
        try:
            __import__(pkg)
        except ImportError:
            missing.append((pkg, cmd, True))

    opt_missing = []
    for pkg, cmd in optional.items():
        try:
            __import__(pkg)
        except ImportError:
            opt_missing.append((pkg, cmd))

    if missing:
        print("\n" + "="*60)
        print("  MISSING REQUIRED PACKAGES")
        print("="*60)
        for pkg, cmd, _ in missing:
            print(f"  ✗  {pkg:25s}  →  {cmd}")
        print("\nPlease install them and run again.")
        print("="*60 + "\n")
        sys.exit(1)

    if opt_missing:
        print("\n" + "="*60)
        print("  OPTIONAL PACKAGES NOT FOUND (Voice features disabled)")
        print("="*60)
        for pkg, cmd in opt_missing:
            print(f"  ○  {pkg:25s}  →  {cmd}")
        print("="*60 + "\n")


# ─────────────────────────────────────────────
# ASSETS CHECK
# ─────────────────────────────────────────────

def ensure_asset_dirs():
    """Create asset directories if they don't exist."""
    dirs = [
        "assets/images",
        "assets/sounds",
        "assets/fonts",
    ]
    base = os.path.dirname(os.path.abspath(__file__))
    for d in dirs:
        path = os.path.join(base, d)
        os.makedirs(path, exist_ok=True)


# ─────────────────────────────────────────────
# MAIN
# ─────────────────────────────────────────────

def main():
    print("\n" + "="*60)
    print("  🌟 ABC Fun Learning — Adaptive AI Educational Game 🌟")
    print("  CCC1243 Artificial Intelligence")
    print("  Albukhary International University")
    print("="*60 + "\n")

    # Checks
    check_dependencies()
    ensure_asset_dirs()

    print("  Starting game …\n")

    try:
        from game import LiteracyGame
        game = LiteracyGame()
        game.run()
    except KeyboardInterrupt:
        print("\nGame closed by user.")
    except Exception as e:
        print(f"\n[ERROR] Unexpected crash: {e}")
        import traceback
        traceback.print_exc()
        print("\nPlease check that all dependencies are installed:")
        print("  pip install -r requirements.txt")
        sys.exit(1)


if __name__ == "__main__":
    main()
