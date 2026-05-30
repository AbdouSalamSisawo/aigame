"""
ui_manager.py
=============
UI Manager — Drawing helpers, colour palette, font loader,
animated widgets, particle system, and screen-transition helpers.

All drawing is done on a pygame Surface passed in at call time so
this module stays stateless (pure rendering).

Course: CCC1243 Artificial Intelligence
Project: Adaptive AI-Driven Educational Game for Early Childhood Literacy
"""

import math
import random
import time
import os

try:
    import pygame
    PYGAME_OK = True
except ImportError:
    PYGAME_OK = False


# ─────────────────────────────────────────────
# COLOUR PALETTE
# ─────────────────────────────────────────────

class Colors:
    # Backgrounds
    BG_SKY        = (135, 206, 250)
    BG_GRASS      = (144, 238, 144)
    BG_DEEP       = (25,  60,  110)

    # Primaries
    YELLOW        = (255, 220,  50)
    ORANGE        = (255, 140,  0)
    RED           = (255,  70,  70)
    GREEN         = ( 80, 200, 120)
    BLUE          = ( 70, 130, 220)
    PURPLE        = (160,  80, 200)
    PINK          = (255, 105, 180)
    CYAN          = ( 80, 220, 220)
    LIME          = (150, 230,  50)

    # UI
    WHITE         = (255, 255, 255)
    BLACK         = ( 20,  20,  20)
    DARK_GRAY     = ( 60,  60,  60)
    LIGHT_GRAY    = (210, 210, 210)
    SHADOW        = (  0,   0,   0, 80)   # RGBA for alpha surfaces

    # Semantic
    CORRECT       = ( 80, 200, 120)
    WRONG         = (255,  80,  80)
    HINT          = (255, 200,  50)
    TIMER_OK      = ( 80, 200, 120)
    TIMER_WARN    = (255, 165,   0)
    TIMER_DANGER  = (255,  60,  60)

    # Button palette (bg, text, border)
    BTN_RED       = ((220, 60,  60), WHITE, (180,  30,  30))
    BTN_GREEN     = (( 60, 180, 90), WHITE, ( 30, 140,  60))
    BTN_BLUE      = (( 60, 130, 220), WHITE, ( 30,  90, 180))
    BTN_YELLOW    = ((255, 200,  40), BLACK, (200, 155,  0))
    BTN_PURPLE    = ((160,  70, 200), WHITE, (120,  40, 160))
    BTN_ORANGE    = ((240, 120,  40), WHITE, (200,  80,  10))

    BUTTON_PALETTE = [BTN_RED, BTN_GREEN, BTN_BLUE, BTN_YELLOW, BTN_PURPLE, BTN_ORANGE]


# ─────────────────────────────────────────────
# FONT MANAGER
# ─────────────────────────────────────────────

class FontManager:
    """Loads and caches pygame fonts."""

    FONT_DIR = os.path.join(os.path.dirname(__file__), "assets", "fonts")

    def __init__(self):
        self._cache = {}

    def get(self, size: int, bold: bool = False) -> "pygame.font.Font":
        key   = (size, bold)
        if key in self._cache:
            return self._cache[key]
        font  = self._load(size, bold)
        self._cache[key] = font
        return font

    def _load(self, size: int, bold: bool) -> "pygame.font.Font":
        if not PYGAME_OK:
            return None
        # Try custom font files first
        candidates = []
        if os.path.isdir(self.FONT_DIR):
            for f in os.listdir(self.FONT_DIR):
                if f.endswith((".ttf", ".otf")):
                    candidates.append(os.path.join(self.FONT_DIR, f))

        for path in candidates:
            try:
                return pygame.font.Font(path, size)
            except Exception:
                pass

        # Fall back to pygame system fonts
        preferred = ["comicsansms", "arial rounded mt bold",
                     "courier new", "freesansbold", "dejavusans"]
        for name in preferred:
            try:
                f = pygame.font.SysFont(name, size, bold=bold)
                if f:
                    return f
            except Exception:
                pass
        return pygame.font.Font(None, size)


# ─────────────────────────────────────────────
# PARTICLE SYSTEM (confetti / celebration)
# ─────────────────────────────────────────────

class Particle:
    COLORS = [Colors.YELLOW, Colors.PINK, Colors.CYAN,
              Colors.LIME,   Colors.ORANGE, Colors.PURPLE]

    def __init__(self, x: int, y: int):
        self.x    = x
        self.y    = y
        self.vx   = random.uniform(-6, 6)
        self.vy   = random.uniform(-12, -4)
        self.size = random.randint(6, 14)
        self.color = random.choice(self.COLORS)
        self.rot  = random.uniform(0, 360)
        self.rot_speed = random.uniform(-8, 8)
        self.life = 1.0
        self.decay = random.uniform(0.015, 0.03)
        self.shape = random.choice(["rect", "circle", "star"])

    def update(self):
        self.x    += self.vx
        self.y    += self.vy
        self.vy   += 0.4   # gravity
        self.rot  += self.rot_speed
        self.life -= self.decay

    @property
    def alive(self) -> bool:
        return self.life > 0

    def draw(self, surface):
        if not self.alive:
            return
        alpha = int(255 * max(0, self.life))
        col   = (*self.color[:3], alpha)
        try:
            tmp = pygame.Surface((self.size * 2, self.size * 2), pygame.SRCALPHA)
            if self.shape == "circle":
                pygame.draw.circle(tmp, col, (self.size, self.size), self.size)
            elif self.shape == "rect":
                rotated = pygame.transform.rotate(
                    pygame.Surface((self.size, self.size), pygame.SRCALPHA), self.rot)
                rotated.fill(col)
                tmp.blit(rotated, (0, 0))
            else:
                # star
                pygame.draw.circle(tmp, col, (self.size, self.size), self.size // 2)
            surface.blit(tmp, (int(self.x) - self.size, int(self.y) - self.size))
        except Exception:
            pass


class ParticleSystem:
    def __init__(self):
        self._particles: list[Particle] = []

    def burst(self, x: int, y: int, count: int = 40):
        for _ in range(count):
            self._particles.append(Particle(x, y))

    def update_and_draw(self, surface):
        self._particles = [p for p in self._particles if p.alive]
        for p in self._particles:
            p.update()
            p.draw(surface)

    def clear(self):
        self._particles.clear()

    @property
    def active(self) -> bool:
        return len(self._particles) > 0


# ─────────────────────────────────────────────
# ANIMATED STAR
# ─────────────────────────────────────────────

def draw_star(surface, cx: int, cy: int, r: int, color,
              points: int = 5, inner_ratio: float = 0.45,
              angle_offset: float = 0.0):
    """Draw a filled star polygon."""
    pts = []
    for i in range(points * 2):
        angle = math.radians(i * 180 / points - 90 + angle_offset)
        radius = r if i % 2 == 0 else r * inner_ratio
        pts.append((
            cx + radius * math.cos(angle),
            cy + radius * math.sin(angle)
        ))
    pygame.draw.polygon(surface, color, pts)


# ─────────────────────────────────────────────
# EMOJI RENDERER (text-based fallback)
# ─────────────────────────────────────────────

def render_emoji(surface, font, emoji_text: str, cx: int, cy: int):
    """Render emoji as text, centred at (cx, cy)."""
    try:
        surf = font.render(emoji_text, True, Colors.BLACK)
        rect = surf.get_rect(center=(cx, cy))
        surface.blit(surf, rect)
    except Exception:
        pass


# ─────────────────────────────────────────────
# DRAWING HELPERS
# ─────────────────────────────────────────────

def draw_rounded_rect(surface, color, rect, radius: int = 20,
                      border_color=None, border_width: int = 0):
    """Draw a filled rounded rectangle, optionally with a border."""
    x, y, w, h = rect
    r = min(radius, w // 2, h // 2)
    try:
        pygame.draw.rect(surface, color, (x + r, y, w - 2*r, h))
        pygame.draw.rect(surface, color, (x, y + r, w, h - 2*r))
        pygame.draw.circle(surface, color, (x + r,     y + r),     r)
        pygame.draw.circle(surface, color, (x + w - r, y + r),     r)
        pygame.draw.circle(surface, color, (x + r,     y + h - r), r)
        pygame.draw.circle(surface, color, (x + w - r, y + h - r), r)
        if border_color and border_width > 0:
            pygame.draw.rect(surface, border_color, (x + r, y, w - 2*r, h), border_width)
            pygame.draw.rect(surface, border_color, (x, y + r, w, h - 2*r), border_width)
            pygame.draw.circle(surface, border_color, (x + r,     y + r),     r, border_width)
            pygame.draw.circle(surface, border_color, (x + w - r, y + r),     r, border_width)
            pygame.draw.circle(surface, border_color, (x + r,     y + h - r), r, border_width)
            pygame.draw.circle(surface, border_color, (x + w - r, y + h - r), r, border_width)
    except Exception:
        pygame.draw.rect(surface, color, rect)


def draw_text_centered(surface, font, text: str, color,
                        cx: int, cy: int,
                        shadow: bool = True,
                        shadow_color=(0, 0, 0)):
    """Draw text centred at (cx, cy) with optional drop-shadow."""
    try:
        surf = font.render(str(text), True, color)
        rect = surf.get_rect(center=(cx, cy))
        if shadow:
            sh = font.render(str(text), True, shadow_color)
            surface.blit(sh, (rect.x + 2, rect.y + 2))
        surface.blit(surf, rect)
    except Exception:
        pass


def draw_text(surface, font, text: str, color, x: int, y: int,
              shadow: bool = False, shadow_color=(0, 0, 0)):
    """Draw text at top-left (x, y)."""
    try:
        surf = font.render(str(text), True, color)
        if shadow:
            sh = font.render(str(text), True, shadow_color)
            surface.blit(sh, (x + 2, y + 2))
        surface.blit(surf, (x, y))
    except Exception:
        pass


def draw_progress_bar(surface, x: int, y: int, w: int, h: int,
                      value: float, max_value: float,
                      bar_color=None, bg_color=(200, 200, 200),
                      radius: int = 8):
    """Draw a rounded progress bar."""
    bar_color = bar_color or Colors.GREEN
    pct   = max(0.0, min(1.0, value / max_value if max_value else 0))
    draw_rounded_rect(surface, bg_color,   (x, y, w, h),         radius)
    if pct > 0:
        draw_rounded_rect(surface, bar_color, (x, y, int(w * pct), h), radius)


def draw_timer_bar(surface, x: int, y: int, w: int, h: int,
                   remaining: float, total: float):
    """Colour-coded timer bar (green → orange → red)."""
    pct = remaining / total if total > 0 else 0
    if pct > 0.5:
        color = Colors.TIMER_OK
    elif pct > 0.25:
        color = Colors.TIMER_WARN
    else:
        color = Colors.TIMER_DANGER
    draw_progress_bar(surface, x, y, w, h, remaining, total,
                      bar_color=color)


# ─────────────────────────────────────────────
# ANIMATED BUTTON CLASS
# ─────────────────────────────────────────────

class AnimatedButton:
    """
    A rounded, animated button.

    Features:
      - hover scale / glow effect
      - click bounce animation
      - colour theme from Colors.BUTTON_PALETTE
    """

    def __init__(self, rect: tuple, label: str, font,
                 colors=None, radius: int = 18):
        self.rect      = list(rect)   # [x, y, w, h]
        self.label     = label
        self.font      = font
        self.colors    = colors or Colors.BTN_BLUE
        self.radius    = radius
        self._hover    = False
        self._scale    = 1.0
        self._anim_t   = 0.0
        self._pressed  = False
        self._press_t  = 0.0

    def update(self, mouse_pos: tuple, dt: float):
        x, y, w, h = self.rect
        self._hover = (x <= mouse_pos[0] <= x + w and
                       y <= mouse_pos[1] <= y + h)
        target_scale = 1.08 if self._hover else 1.0
        self._scale += (target_scale - self._scale) * min(1.0, dt * 10)

        if self._pressed:
            self._press_t += dt
            if self._press_t > 0.15:
                self._pressed = False
                self._press_t = 0.0

    def handle_click(self, mouse_pos: tuple) -> bool:
        x, y, w, h = self.rect
        hit = (x <= mouse_pos[0] <= x + w and
               y <= mouse_pos[1] <= y + h)
        if hit:
            self._pressed = True
            self._press_t = 0.0
        return hit

    def draw(self, surface):
        x, y, w, h = self.rect
        bg, fg, border = self.colors

        # Press squish
        if self._pressed:
            scale_y = 0.92
            y_off   = int(h * 0.04)
        else:
            scale_y = self._scale
            y_off   = 0

        dw  = int(w * self._scale)
        dh  = int(h * scale_y)
        dx  = x - (dw - w) // 2
        dy  = y - (dh - h) // 2 + y_off

        # Shadow
        draw_rounded_rect(surface, (0, 0, 0, 60),
                          (dx + 4, dy + 6, dw, dh), self.radius)

        # Glow on hover
        if self._hover:
            glow_rect = (dx - 4, dy - 4, dw + 8, dh + 8)
            glow_col  = tuple(min(255, c + 60) for c in bg)
            draw_rounded_rect(surface, glow_col, glow_rect, self.radius + 4)

        # Body
        draw_rounded_rect(surface, bg,     (dx, dy, dw, dh), self.radius,
                          border_color=border, border_width=3)

        # Label
        draw_text_centered(surface, self.font, self.label, fg,
                           dx + dw // 2, dy + dh // 2)


# ─────────────────────────────────────────────
# BACKGROUND RENDERER
# ─────────────────────────────────────────────

class BackgroundRenderer:
    """Draws an animated sky + cloud + grass background."""

    def __init__(self, width: int, height: int):
        self.w       = width
        self.h       = height
        self._t      = 0.0
        self._clouds = [
            {"x": random.randint(0, width), "y": random.randint(30, 150),
             "speed": random.uniform(0.2, 0.6), "size": random.randint(60, 120)}
            for _ in range(5)
        ]
        self._stars = [
            {"x": random.randint(0, width), "y": random.randint(0, height // 2),
             "r": random.randint(2, 6), "phase": random.uniform(0, 2 * math.pi)}
            for _ in range(30)
        ]

    def update(self, dt: float):
        self._t += dt
        for c in self._clouds:
            c["x"] += c["speed"]
            if c["x"] > self.w + c["size"]:
                c["x"] = -c["size"]

    def draw(self, surface, night_mode: bool = False):
        # Sky gradient (approximate with filled rects)
        if night_mode:
            top_col = (15, 20, 60)
            bot_col = (30, 50, 100)
        else:
            top_col = (100, 180, 255)
            bot_col = (200, 230, 255)

        steps = 8
        for i in range(steps):
            frac = i / steps
            col  = tuple(int(top_col[j] + (bot_col[j] - top_col[j]) * frac)
                         for j in range(3))
            pygame.draw.rect(surface, col,
                             (0, int(self.h * frac / 1),
                              self.w, self.h // steps + 2))

        # Stars at night
        if night_mode:
            for s in self._stars:
                alpha = 0.5 + 0.5 * math.sin(self._t * 2 + s["phase"])
                col   = tuple(int(200 * alpha) for _ in range(3))
                pygame.draw.circle(surface, col,
                                   (int(s["x"]), int(s["y"])), s["r"])

        # Clouds
        if not night_mode:
            for c in self._clouds:
                cx, cy, cs = int(c["x"]), int(c["y"]), int(c["size"])
                pygame.draw.ellipse(surface, (255, 255, 255),
                                    (cx, cy, cs, cs // 2))
                pygame.draw.ellipse(surface, (255, 255, 255),
                                    (cx + cs // 4, cy - cs // 5,
                                     cs // 2, cs // 2))

        # Ground
        grass_y = int(self.h * 0.82)
        pygame.draw.rect(surface, (100, 200, 100),
                         (0, grass_y, self.w, self.h - grass_y))
        # Darker strip
        pygame.draw.rect(surface, (70, 160, 70),
                         (0, grass_y, self.w, 12))

        # Floating decorative dots
        for i in range(6):
            angle = self._t * 0.5 + i * math.pi / 3
            bx = int(self.w * 0.5 + math.cos(angle) * self.w * 0.42)
            by = int(self.h * 0.5 + math.sin(angle) * self.h * 0.18)
            col = [Colors.YELLOW, Colors.PINK, Colors.CYAN,
                   Colors.ORANGE, Colors.LIME, Colors.PURPLE][i]
            r = int(18 + 6 * math.sin(self._t + i))
            pygame.draw.circle(surface, (*col, 60), (bx, by), r)


# ─────────────────────────────────────────────
# FLOATING SCORE POPUP
# ─────────────────────────────────────────────

class ScorePopup:
    """Animated "+N ⭐" popup that floats upward and fades."""

    def __init__(self, x: int, y: int, text: str, color):
        self.x     = x
        self.y     = float(y)
        self.text  = text
        self.color = color
        self.life  = 1.0
        self.vy    = -2.0

    def update(self):
        self.y    += self.vy
        self.life -= 0.02

    @property
    def alive(self) -> bool:
        return self.life > 0

    def draw(self, surface, font):
        alpha = int(255 * max(0, self.life))
        col   = (*self.color[:3],)
        try:
            surf = font.render(self.text, True, col)
            surface.blit(surf, (int(self.x), int(self.y)))
        except Exception:
            pass
