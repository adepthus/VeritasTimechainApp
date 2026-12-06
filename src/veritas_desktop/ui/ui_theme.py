# -*- coding: utf-8 -*-
"""Neon dialog chrome tokens + WCAG contrast (independent of HUD/watermark text_color)."""

from __future__ import annotations

import re
from typing import Any, Dict, Optional

NEON_THEME_MAP = {
    "matrix": {
        "accent": "#00ff41",
        "accent_hover": "#39ff14",
        "bg_dialog": "#040b05",
        "bg_pane": "#08170b",
        "bg_tab": "#0d2412",
        "fg_text": "#dcfce7",
        "fg_sec": "#86efac",
        "border": "#13381a",
        "border_input": "#1a4a23",
        "bg_input": "#051207",
    },
    "veritas": {
        "accent": "#00ffcc",
        "accent_hover": "#38bdf8",
        "bg_dialog": "#060a14",
        "bg_pane": "#0a1122",
        "bg_tab": "#0f1a30",
        "fg_text": "#e2e8f0",
        "fg_sec": "#94a3b8",
        "border": "#1e293b",
        "border_input": "#24354f",
        "bg_input": "#0a1122",
    },
    "icefire": {
        "accent": "#38bdf8",
        "accent_hover": "#00e5ff",
        "bg_dialog": "#070d18",
        "bg_pane": "#101c30",
        "bg_tab": "#182844",
        "fg_text": "#f0f9ff",
        "fg_sec": "#93c5fd",
        "border": "#1e3a5f",
        "border_input": "#2b4f7a",
        "bg_input": "#0a1220",
    },
    "outrun": {
        "accent": "#ff007f",
        "accent_hover": "#00f0ff",
        "bg_dialog": "#11081f",
        "bg_pane": "#1e0e35",
        "bg_tab": "#2d154f",
        "fg_text": "#fdf2f8",
        "fg_sec": "#f472b6",
        "border": "#4c1d95",
        "border_input": "#6b21a8",
        "bg_input": "#180b2c",
    },
    "cyberpunk": {
        "accent": "#ffe600",
        "accent_hover": "#06b6d4",
        "bg_dialog": "#0f0f17",
        "bg_pane": "#1a1a2e",
        "bg_tab": "#252542",
        "fg_text": "#fef9c3",
        "fg_sec": "#fde047",
        "border": "#3f3f6e",
        "border_input": "#57578f",
        "bg_input": "#141424",
    },
    "toxic": {
        "accent": "#a3e635",
        "accent_hover": "#22c55e",
        "bg_dialog": "#091206",
        "bg_pane": "#11220c",
        "bg_tab": "#193312",
        "fg_text": "#f7fee7",
        "fg_sec": "#bef264",
        "border": "#28521c",
        "border_input": "#387027",
        "bg_input": "#0d1a09",
    },
    "bitcoin": {
        "accent": "#f7931a",
        "accent_hover": "#ff9900",
        "bg_dialog": "#140d04",
        "bg_pane": "#241808",
        "bg_tab": "#36240d",
        "fg_text": "#fffbeb",
        "fg_sec": "#fde68a",
        "border": "#543714",
        "border_input": "#734c1b",
        "bg_input": "#1a1105",
    },
}

_ACCENT_HEXES = (
    "#00ffcc", "#00d4ff", "#38bdf8", "#00ff41",
    "#F5A623", "#f5a623", "#ffe600",
)
_FG_TEXT_HEXES = ("#E0E0E0", "#e2e8f0", "#f8fafc", "#FFFFFF", "#ffffff")
_FG_SEC_HEXES = ("#8899AA", "#8899aa", "#94a3b8", "#a0aec0", "#6C757D", "#64748b")
_BG_DARK_HEXES = (
    "#0D1625", "#0D1117", "#0f172a", "#060a14",
    "#0D1B2A", "#0E1724", "#1a1a1a",
)
_BORDER_HEXES = ("#1F2E43", "#1e293b", "#334155", "#334455")
_STATUS_HEXES = ("#E74C3C", "#2ECC71", "#e74c3c", "#2ecc71")

_MINIMALIST_OVERRIDE = {
    "bg_dialog": "#14191f",
    "bg_pane": "#1a202c",
    "bg_tab": "#232d3d",
    "fg_text": "#cbd5e0",
    "fg_sec": "#a0aec0",
    "border": "#4a5568",
    "border_input": "#4a5568",
    "bg_input": "#101419",
}

_ACTION_BG_RE = re.compile(
    r"background(?:-color)?\s*:\s*(?:qlineargradient|#(?!0[dD]1625|0[dD]1117|0f172a|060a14|"
    r"0[dD]1[bB]2[aA]|0[eE]1724|1[aA]1[aA]1[aA]|1[eE]293[bB]|1[fF]2[eE]43|334155|334455)[0-9A-Fa-f]{6})",
    re.I,
)


def _cfg_get(config: Any, key: str, default: Any = None) -> Any:
    if config is None:
        return default
    if isinstance(config, dict):
        val = config.get(key, default)
        return default if val is None else val
    getter = getattr(config, "get", None)
    if callable(getter):
        try:
            val = getter(key, default)
        except TypeError:
            val = getter(key)
        return default if val is None else val
    return default


def _parse_hex(color: str):
    raw = str(color or "").strip().lstrip("#")
    if len(raw) == 3:
        raw = "".join(ch * 2 for ch in raw)
    if len(raw) < 6:
        return (0, 0, 0)
    try:
        return int(raw[0:2], 16), int(raw[2:4], 16), int(raw[4:6], 16)
    except ValueError:
        return (0, 0, 0)


def _srgb_channel(value: int) -> float:
    c = max(0, min(255, int(value))) / 255.0
    if c <= 0.04045:
        return c / 12.92
    return ((c + 0.055) / 1.055) ** 2.4


def relative_luminance(color: str) -> float:
    r, g, b = _parse_hex(color)
    return 0.2126 * _srgb_channel(r) + 0.7152 * _srgb_channel(g) + 0.0722 * _srgb_channel(b)


def contrast_ratio(fg: str, bg: str) -> float:
    l1 = relative_luminance(fg)
    l2 = relative_luminance(bg)
    lighter, darker = (l1, l2) if l1 >= l2 else (l2, l1)
    return (lighter + 0.05) / (darker + 0.05)


def ensure_contrast(fg: str, bg: str, min_ratio: float = 4.5) -> str:
    if contrast_ratio(fg, bg) >= min_ratio:
        return fg
    white, black = "#ffffff", "#0a0a0a"
    return white if contrast_ratio(white, bg) >= contrast_ratio(black, bg) else black


def _accent_fg(accent: str) -> str:
    return "#000000" if contrast_ratio("#000000", accent) >= contrast_ratio("#ffffff", accent) else "#ffffff"


def ui_theme_tokens(config: Any = None) -> Dict[str, str]:
    """Return dialog chrome tokens for the active neon theme (never HUD text_color)."""
    neon = str(_cfg_get(config, "glass_neon_theme", "veritas") or "veritas").lower()
    tpl = str(_cfg_get(config, "widget_template", "3d_glass_plate") or "3d_glass_plate").lower()
    tokens = dict(NEON_THEME_MAP.get(neon, NEON_THEME_MAP["veritas"]))
    if tpl == "minimalist":
        tokens.update(_MINIMALIST_OVERRIDE)
    pane = tokens["bg_pane"]
    tokens["fg_text"] = ensure_contrast(tokens["fg_text"], pane, 4.5)
    tokens["fg_sec"] = ensure_contrast(tokens["fg_sec"], pane, 4.5)
    tokens["accent_fg"] = _accent_fg(tokens["accent"])
    return tokens


def _hex_union_pattern(hexes) -> re.Pattern:
    parts = sorted({h.lower() for h in hexes}, key=len, reverse=True)
    return re.compile("|".join(re.escape(h) for h in parts), re.I)


_ACCENT_RE = _hex_union_pattern(_ACCENT_HEXES)
_FG_TEXT_RE = _hex_union_pattern(_FG_TEXT_HEXES)
_FG_SEC_RE = _hex_union_pattern(_FG_SEC_HEXES)
_BG_DARK_RE = _hex_union_pattern(_BG_DARK_HEXES)
_BORDER_RE = _hex_union_pattern(_BORDER_HEXES)
_STATUS_RE = _hex_union_pattern(_STATUS_HEXES)

def rewrite_chrome_hexes(text: str, tokens: Dict[str, str], *, is_button: bool = False,
                         is_input: bool = False) -> str:
    """Substitute known Veritas chrome hexes with the active theme tokens."""
    if not text:
        return text

    placeholders = []

    def _stash(value: str) -> str:
        placeholders.append(value)
        return f"__VERITAS_KEEP_{len(placeholders) - 1}__"

    out = text
    # Preserve intentional status colours (error / ok).
    out = _STATUS_RE.sub(lambda m: _stash(m.group(0)), out)

    # Do not treat `background-color:` as `color:`.
    bg_token = tokens["bg_input"] if is_input else tokens["bg_dialog"]
    preserve_button_fg = is_button and bool(_ACTION_BG_RE.search(text))

    # Stash `color: <dark chrome>` (button contrast text on a filled control).
    dark_as_fg = re.compile(
        r"(?<![-a-zA-Z])(color\s*:\s*)(" + _BG_DARK_RE.pattern + r")",
        re.I,
    )
    out = dark_as_fg.sub(lambda m: _stash(m.group(0)), out)

    if preserve_button_fg:
        out = re.compile(
            r"(?<![-a-zA-Z])color\s*:\s*(#FFFFFF|#ffffff|#fff\b|#000000|#000\b|white|black)\b",
            re.I,
        ).sub(lambda m: _stash(m.group(0)), out)

    out = _ACCENT_RE.sub(tokens["accent"], out)
    out = _FG_SEC_RE.sub(tokens["fg_sec"], out)
    out = _FG_TEXT_RE.sub(tokens["fg_text"], out)
    if not preserve_button_fg:
        out = re.compile(
            r"(?<![-a-zA-Z])(color\s*:\s*)(white)\b",
            re.I,
        ).sub(lambda m: m.group(1) + tokens["fg_text"], out)
    out = _BG_DARK_RE.sub(bg_token, out)
    # Border hexes used as fills (e.g. slate #1e293b on a QTextEdit) become pane/input, not border-on-border.
    fill_from_border = tokens["bg_input"] if is_input else tokens["bg_pane"]
    out = re.compile(
        r"(background(?:-color)?\s*:\s*)(" + _BORDER_RE.pattern + r")",
        re.I,
    ).sub(lambda m: m.group(1) + fill_from_border, out)
    out = _BORDER_RE.sub(tokens["border"], out)

    for i, val in enumerate(placeholders):
        out = out.replace(f"__VERITAS_KEEP_{i}__", val)
    return out



def remap_inline_stylesheets(root, tokens: Optional[Dict[str, str]] = None) -> None:
    """Walk child widgets and rewrite hardcoded chrome hexes using stored originals."""
    if root is None:
        return
    if tokens is None:
        tokens = ui_theme_tokens(getattr(root, "config", None))
    try:
        from PyQt5.QtWidgets import (
            QWidget, QLabel, QPushButton, QLineEdit, QTextEdit, QPlainTextEdit,
            QComboBox, QSpinBox, QDoubleSpinBox,
        )
    except Exception:
        return

    # Skip the root: callers set its QSS from tokens already. Only rewrite
    # children that still carry hardcoded Veritas chrome hexes.
    widgets = []
    try:
        widgets.extend(root.findChildren(QWidget))
    except Exception:
        pass

    input_types = (QLineEdit, QTextEdit, QPlainTextEdit, QComboBox, QSpinBox, QDoubleSpinBox)
    for w in widgets:
        try:
            if bool(w.property("_veritas_swatch")):
                continue
        except Exception:
            pass
        is_btn = isinstance(w, QPushButton)
        is_input = isinstance(w, input_types)
        orig_ss = w.property("_veritas_orig_ss")
        if orig_ss is None:
            orig_ss = w.styleSheet() or ""
            w.setProperty("_veritas_orig_ss", orig_ss)
        if orig_ss:
            new_ss = rewrite_chrome_hexes(orig_ss, tokens, is_button=is_btn, is_input=is_input)
            if new_ss != w.styleSheet():
                w.setStyleSheet(new_ss)
        if isinstance(w, QLabel):
            orig_txt = w.property("_veritas_orig_txt")
            if orig_txt is None:
                orig_txt = w.text() if hasattr(w, "text") else ""
                w.setProperty("_veritas_orig_txt", orig_txt)
            if orig_txt and ("#" in orig_txt or "color:" in orig_txt.lower()):
                new_txt = rewrite_chrome_hexes(orig_txt, tokens, is_button=False, is_input=False)
                if new_txt != w.text():
                    w.setText(new_txt)


def dialog_base_qss(tokens: Dict[str, str]) -> str:
    """Compact chrome QSS for secondary windows (HWI / Nostr / identity)."""
    return f"""
        QDialog {{
            background-color: {tokens["bg_dialog"]};
            color: {tokens["fg_text"]};
        }}
        QLabel {{
            color: {tokens["fg_text"]};
            background-color: transparent;
        }}
        QLineEdit, QTextEdit, QPlainTextEdit, QComboBox, QSpinBox {{
            background-color: {tokens["bg_input"]};
            color: {tokens["fg_text"]};
            border: 1px solid {tokens["border_input"]};
            border-radius: 4px;
        }}
        QTabWidget::pane {{
            border: 1px solid {tokens["border"]};
            background-color: {tokens["bg_pane"]};
        }}
        QTabBar::tab {{
            background-color: {tokens["bg_tab"]};
            color: {tokens["fg_sec"]};
            padding: 9px 22px 8px 22px;
            min-width: 6.5em;
            margin-right: 4px;
            border: 1px solid {tokens["border"]};
        }}
        QTabBar::tab:selected {{
            background-color: {tokens["bg_pane"]};
            color: {tokens["accent"]};
            padding-top: 6px;
            border-top: 3px solid {tokens["accent"]};
            border-bottom: 2px solid {tokens["accent"]};
        }}
        QPushButton {{
            background-color: {tokens["bg_tab"]};
            color: {tokens["fg_text"]};
            border: 1px solid {tokens["border"]};
            border-radius: 4px;
            padding: 6px 12px;
            font-weight: bold;
        }}
        QPushButton:hover {{
            background-color: {tokens["bg_pane"]};
            border-color: {tokens["accent"]};
            color: {tokens["accent"]};
        }}
        QCheckBox, QRadioButton {{
            color: {tokens["fg_text"]};
            background-color: transparent;
        }}
    """

def ensure_checkmark_icon_path(fg_hex: str = "#000000") -> str:
    """Generate and cache a crisp 16x16 checkmark PNG for QCheckBox::indicator:checked."""
    import os
    import tempfile
    safe_hex = re.sub(r"[^0-9a-fA-F]", "", str(fg_hex or "000000"))[:6] or "000000"
    path = os.path.join(tempfile.gettempdir(), f"veritas_checkbox_check_{safe_hex}.png")
    if os.path.isfile(path) and os.path.getsize(path) > 0:
        return path.replace("\\", "/")
    try:
        from PyQt5.QtCore import Qt, QPointF
        from PyQt5.QtGui import QColor, QImage, QPainter, QPen
        img = QImage(16, 16, QImage.Format_ARGB32)
        img.fill(Qt.transparent)
        p = QPainter(img)
        p.setRenderHint(QPainter.Antialiasing, True)
        pen = QPen(QColor(f"#{safe_hex}"))
        pen.setWidthF(2.3)
        pen.setCapStyle(Qt.RoundCap)
        pen.setJoinStyle(Qt.RoundJoin)
        p.setPen(pen)
        p.drawLine(QPointF(3.5, 8.3), QPointF(6.6, 11.6))
        p.drawLine(QPointF(6.6, 11.6), QPointF(12.6, 4.6))
        p.end()
        if img.save(path, "PNG"):
            return path.replace("\\", "/")
    except Exception:
        pass
    return ""


def configure_unclipped_tabs(tabs, *, expanding: bool = True) -> None:
    if tabs is None:
        return
    try:
        from qt_compat import Qt
    except Exception:
        try:
            from PyQt5.QtCore import Qt
        except Exception:
            return
    try:
        bar = tabs.tabBar()
        bar.setElideMode(Qt.ElideNone)
        bar.setExpanding(bool(expanding))
        # Synchronize QFont boldness with QSS font-weight: bold so Qt measures
        # full bold glyph widths in tabSizeHint and never clips the final char.
        f = bar.font()
        f.setBold(True)
        bar.setFont(f)
        if hasattr(tabs, 'setUsesScrollButtons'):
            tabs.setUsesScrollButtons(True)
        if hasattr(tabs, 'setDocumentMode'):
            tabs.setDocumentMode(True)
    except Exception:
        pass

