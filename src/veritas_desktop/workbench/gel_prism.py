# -*- coding: utf-8 -*-
"""Żelowy pryzmat kostki. Receptura z hasha bloku, jak stos kanałów w Bryce 3D.

Cztery kanały: gęstość, załamanie, wtrącenie, powierzchnia.
Każdy jest liczbą z ziarna bloku, nie mapą bitową.
"""
import math


def _mix(height, shift):
    h = (int(height) * 0x9E3779B1 + (shift * 0x85EBCA6B)) & 0xFFFFFFFF
    h ^= h >> 16
    h = (h * 0x7FEB352D) & 0xFFFFFFFF
    h ^= h >> 15
    return ((h >> 8) & 255) / 255.0


def recipe_from_block(block_height):
    """Odlew substancji. Ten sam blok daje ten sam żel."""
    density = 0.28 + 0.62 * _mix(block_height, 1)
    refraction = 1.12 + 0.85 * _mix(block_height, 2)
    dispersion = 0.12 + 0.78 * _mix(block_height, 3)
    inclusion = _mix(block_height, 4)
    surface = 0.03 + 0.16 * _mix(block_height, 5)
    hue = _mix(block_height, 6)
    # pigment z hasha, nie z motywu HUD
    angle = hue * math.tau
    r = int(40 + 180 * (0.5 + 0.5 * math.cos(angle)))
    g = int(50 + 170 * (0.5 + 0.5 * math.cos(angle + 2.1)))
    b = int(70 + 160 * (0.5 + 0.5 * math.cos(angle + 4.2)))
    return {
        "density": density,
        "refraction": refraction,
        "dispersion": dispersion,
        "inclusion": inclusion,
        "surface": surface,
        "rgb": (r, g, b),
    }


def warp_unit_corners(corners, time_s, recipe):
    """Ścianka pudła staje się pryzmatem. Gęsty żel ściąga róg bliżej środka."""
    density = float(recipe.get("density", 0.5))
    # n=2 kula, większe n zostawia kryształ. Oś (1,0,0) zostaje na 1.
    n = 2.0 + (1.0 - density) * 6.0
    surface = float(recipe.get("surface", 0.08))
    out = []
    for x, y, z in corners:
        ax, ay, az = abs(x), abs(y), abs(z)
        span = (ax ** n + ay ** n + az ** n) ** (1.0 / n) if (ax or ay or az) else 1.0
        span = max(span, 1e-8)
        sx, sy, sz = x / span, y / span, z / span
        wave = surface * math.sin(time_s * 1.4 + x * 3.1 + y * 2.4 + z * 4.2)
        breath = 1.0 + wave
        out.append((sx * breath, sy * breath, sz * breath))
    return out


def step_gel(vx, vy, impulse=0.0, bass=0.0):
    """Prędkość kątowa gaśnie jak w gęstym żelu. Zostaje wolny dryf."""
    damp = 0.992
    drift_x = 0.00115 * (1.0 - damp)
    drift_y = 0.0008 * (1.0 - damp)
    vx = float(vx) * damp + drift_x + float(bass) * 0.003
    vy = float(vy) * damp + drift_y + float(bass) * 0.002
    vx += float(impulse) * 0.08
    vy += float(impulse) * 0.11
    vx = max(-0.045, min(0.045, vx))
    vy = max(-0.045, min(0.045, vy))
    return vx, vy
