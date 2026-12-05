# -*- coding: utf-8 -*-
"""
Veritas Timechain Suite — Block FX Engine v2 (sesja /8888)
==========================================================
Kinowy system efektów "znaleziono blok":
  - Fraktalne błyskawice z sub-rozgałęzieniami i aberracją chromatyczną
  - Prawdziwy particle system (pozycja + prędkość + grawitacja + drag + fade)
  - Screen shake (wibracja płyty)
  - Impact flash (radialny błysk)
  - Pęknięcia granitu (linie radialne)
  - 5 motywów: lightning / fire / water / wind / granite

Czysty moduł (bez Qt) — testowalny headless.
"""
import math
import random as _random_mod

# ── Złożoność wyładowań (1=prosty .. 5=ultra) ──────────────────────────────
COMPLEXITY_PRESETS = {
    1: {"main_paths": 1, "segments": 6,  "branch_p": 0.05, "sparks": 8,   "jitter": 0.12,
        "glow_layers": 2, "flicker": 0, "max_depth": 5, "sub_branch_p": 0.0,
        "particles": 15, "shake_ms": 0},
    2: {"main_paths": 1, "segments": 12, "branch_p": 0.18, "sparks": 16,  "jitter": 0.18,
        "glow_layers": 3, "flicker": 1, "max_depth": 6, "sub_branch_p": 0.1,
        "particles": 30, "shake_ms": 80},
    3: {"main_paths": 2, "segments": 18, "branch_p": 0.32, "sparks": 28,  "jitter": 0.24,
        "glow_layers": 4, "flicker": 2, "max_depth": 7, "sub_branch_p": 0.2,
        "particles": 50, "shake_ms": 150},
    4: {"main_paths": 3, "segments": 26, "branch_p": 0.48, "sparks": 45,  "jitter": 0.30,
        "glow_layers": 5, "flicker": 3, "max_depth": 8, "sub_branch_p": 0.3,
        "particles": 80, "shake_ms": 220},
    5: {"main_paths": 4, "segments": 36, "branch_p": 0.65, "sparks": 70,  "jitter": 0.36,
        "glow_layers": 6, "flicker": 5, "max_depth": 9, "sub_branch_p": 0.4,
        "particles": 120, "shake_ms": 300},
}

COMPLEXITY_LABELS = {
    1: "Prosty (klasyczny)", 2: "Rozbudowany",
    3: "Zaawansowany (rozgałęzienia)", 4: "Realistyczny",
    5: "Ultra-realistic (full chaos)",
}

THEME_PALETTES = {
    "lightning": {"label": "⚡ Błyskawica", "core": (255, 255, 255), "glow": (90, 170, 255),
                  "particles": (160, 210, 255), "flash": (200, 220, 255)},
    "fire":      {"label": "🔥 Ogień", "core": (255, 236, 180), "glow": (255, 110, 20),
                  "particles": (255, 170, 40), "flash": (255, 180, 80)},
    "water":     {"label": "💧 Woda", "core": (210, 245, 255), "glow": (40, 140, 220),
                  "particles": (120, 200, 240), "flash": (150, 210, 255)},
    "wind":      {"label": "🌬 Wiatr", "core": (235, 255, 235), "glow": (150, 220, 170),
                  "particles": (200, 235, 205), "flash": (190, 240, 200)},
    "granite":   {"label": "🪨 Granit", "core": (240, 240, 238), "glow": (170, 175, 185),
                  "particles": (210, 210, 205), "flash": (220, 220, 215)},
}

GRANITE_VARIANTS = {
    "grey":  {"label": "Granit szary",    "base": (136, 136, 140), "dark": (72, 72, 78),   "light": (205, 205, 208)},
    "red":   {"label": "Granit czerwony", "base": (128, 74, 66),   "dark": (74, 38, 34),   "light": (196, 132, 120)},
    "black": {"label": "Bazalt czarny",   "base": (42, 42, 48),    "dark": (18, 18, 22),   "light": (96, 98, 108)},
    "green": {"label": "Granit zielony",  "base": (74, 95, 77),    "dark": (38, 52, 40),   "light": (140, 165, 142)},
}


def theme_palette(theme):
    return THEME_PALETTES.get(theme, THEME_PALETTES["lightning"])


def granite_palette(variant):
    return GRANITE_VARIANTS.get(variant, GRANITE_VARIANTS["grey"])


# ── Fraktalna błyskawica ────────────────────────────────────────────────────
def _subdivide_deep(p1, p2, disp, seg_left, branch_p, sub_bp, jitter,
                    rng, paths, depth, max_depth):
    x1, y1 = p1
    x2, y2 = p2
    if seg_left <= 0 or depth > max_depth:
        paths[-1].append((x2, y2))
        return
    mx, my = (x1 + x2) / 2, (y1 + y2) / 2
    dx, dy = x2 - x1, y2 - y1
    dist = math.hypot(dx, dy) or 1
    nx, ny = -dy / dist, dx / dist
    off = rng.uniform(-1, 1) * disp * jitter
    mx += nx * off
    my += ny * off
    paths[-1].append((mx, my))
    # rozgałęzienie
    if seg_left > 2 and rng.random() < branch_p:
        ang = math.atan2(dy, dx) + rng.uniform(-1.2, 1.2)
        bl = dist * rng.uniform(0.3, 0.65)
        bx, by = mx + math.cos(ang) * bl, my + math.sin(ang) * bl
        paths.append([(mx, my)])
        _subdivide_deep((mx, my), (bx, by), disp * 0.5,
                        max(2, seg_left // 3), sub_bp, sub_bp, jitter,
                        rng, paths, depth + 1, max_depth)
    _subdivide_deep((mx, my), (x2, y2), disp * 0.6,
                    seg_left - 1, branch_p, sub_bp, jitter,
                    rng, paths, depth + 1, max_depth)


def generate_discharge(w, h, complexity, rng=None):
    """Generuje fraktalne błyskawice + cząsteczki + shake. Za każdym razem INNE."""
    rng = rng or _random_mod
    c = COMPLEXITY_PRESETS[max(1, min(5, int(complexity)))]
    paths = []
    for _ in range(c["main_paths"]):
        sx = rng.uniform(w * 0.1, w * 0.9)
        ex = rng.uniform(w * 0.1, w * 0.9)
        paths.append([(sx, -6)])
        _subdivide_deep((sx, -6), (ex, h + 6), h * 0.14,
                        c["segments"], c["branch_p"], c["sub_branch_p"],
                        c["jitter"], rng, paths, 0, c["max_depth"])
    # cząsteczki z prędkością i grawitacją
    particles = []
    for _ in range(c["particles"]):
        px = rng.uniform(0, w)
        py = rng.uniform(0, h * 0.4)
        ang = rng.uniform(0, 2 * math.pi)
        speed = rng.uniform(0.5, 3.5)
        particles.append({
            "x": px, "y": py,
            "vx": math.cos(ang) * speed,
            "vy": math.sin(ang) * speed - 0.5,
            "life": rng.uniform(0.4, 1.0),
            "size": rng.uniform(1.0, 3.5),
        })
    # pęknięcia granitowe (radialne linie z centrum)
    cracks = []
    nc = rng.randint(4, 8)
    cx, cy = w / 2, h * 0.35
    for _ in range(nc):
        ang = rng.uniform(0, 2 * math.pi)
        length = rng.uniform(h * 0.1, h * 0.3)
        pts = [(cx, cy)]
        steps = rng.randint(3, 6)
        for s_i in range(steps):
            ang += rng.uniform(-0.5, 0.5)
            step_len = length / steps
            px = pts[-1][0] + math.cos(ang) * step_len
            py = pts[-1][1] + math.sin(ang) * step_len
            pts.append((px, py))
        cracks.append(pts)
    return {
        "paths": paths, "particles": particles, "cracks": cracks,
        "preset": c, "shake_ms": c["shake_ms"],
        "flash_r": h * 0.25,
    }


# ── Granit ──────────────────────────────────────────────────────────────────
def generate_granite(w, h, variant="grey", rng=None, cell=3):
    from PIL import Image, ImageDraw
    rng = rng or _random_mod
    pal = granite_palette(variant)
    img = Image.new("RGBA", (max(1, int(w)), max(1, int(h))), pal["base"] + (255,))
    draw = ImageDraw.Draw(img)
    cw, ch = max(1, int(w)), max(1, int(h))
    for yy in range(0, ch, cell):
        for xx in range(0, cw, cell):
            roll = rng.random()
            if roll < 0.18:
                col = pal["dark"]
            elif roll < 0.42:
                col = pal["light"]
            else:
                continue
            jitter = rng.randint(-1, 1)
            draw.point((min(cw - 1, xx + jitter), min(ch - 1, yy + jitter)),
                       col + (rng.randint(90, 200),))
    return img


def engrave_offsets(angle_deg, distance):
    rad = math.radians(angle_deg)
    dx = math.cos(rad) * distance
    dy = math.sin(rad) * distance
    return (-dx, -dy, dx, dy)


# ── Hover scale ──────────────────────────────────────────────────────────────
def next_hover_scale(current, target, speed=0.15):
    speed = max(0.01, min(1.0, float(speed)))
    diff = target - current
    if abs(diff) < 0.001:
        return target
    return current + diff * speed


def clamp_scale(value, lo=0.3, hi=4.0):
    return max(lo, min(hi, float(value)))


def blockfx_state_new():
    return {"active": False, "start": 0.0, "duration_ms": 0, "theme": "lightning",
            "complexity": 3, "data": None, "color_mode": "theme", "granite_img": None,
            "variant": "grey", "particles_live": None, "shake_offset": (0, 0)}


def fx_progress(now_ms, start_ms, duration_ms):
    if duration_ms <= 0:
        return 1.0
    return max(0.0, min(1.0, (now_ms - start_ms) / float(duration_ms)))


def update_particles(particles, dt=0.016, gravity=4.0, drag=0.99):
    """Jeden krok fizyki cząsteczek. Mutuje listę in-place, usuwa martwe."""
    alive = []
    for p in particles:
        p["x"] += p["vx"] * dt * 60
        p["y"] += p["vy"] * dt * 60
        p["vy"] += gravity * dt
        p["vx"] *= drag
        p["life"] -= dt / 1.5
        if p["life"] > 0:
            alive.append(p)
    return alive


def compute_shake(progress, shake_ms, now_ms, start_ms):
    """Losowy offset (dx, dy) dla screen shake. Zanika po shake_ms."""
    elapsed = now_ms - start_ms
    if elapsed > shake_ms or shake_ms <= 0:
        return (0.0, 0.0)
    decay = 1.0 - (elapsed / shake_ms)
    amp = 4.0 * decay * decay
    return (_random_mod.uniform(-amp, amp), _random_mod.uniform(-amp, amp))
