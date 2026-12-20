# -*- coding: utf-8 -*-
"""
Veritas Timechain Widget — Live Real-Time Appearance & HUD Customizer
=====================================================================
Pływający, niemodalny panel umożliwiający natychmiastowe dostosowywanie wyglądu,
motywów neonowych, modułów HUD, spektrometru oraz efektów 3D na żywo bez zamykania menu.
"""

import logging
from PyQt5.QtCore import Qt, QPoint
from PyQt5.QtWidgets import (
    QDialog, QWidget, QVBoxLayout, QHBoxLayout, QGridLayout,
    QLabel, QCheckBox, QListWidget, QListWidgetItem, QSlider, QPushButton,
    QFrame, QScrollArea, QTabWidget, QGroupBox, QSpinBox, QComboBox, QColorDialog,
    QDoubleSpinBox, QLineEdit, QRadioButton, QButtonGroup
)
from PyQt5.QtGui import QColor, QFont, QMouseEvent
from ui_theme import configure_unclipped_tabs, ui_theme_tokens, remap_inline_stylesheets

NEON_THEMES = [
    ("⚡ Veritas Cyan / Purple", "veritas", "#00d4ff"),
    ("🌆 Cyberpunk Magenta / Cyan", "cyberpunk", "#ff00ff"),
    ("🟩 Matrix Lime / Emerald", "matrix", "#39ff14"),
    ("🌴 Outrun Hot Pink / Cyan", "outrun", "#ff007f"),
    ("🧪 Toxic Acid Lime / Violet", "toxic", "#ccff00"),
    ("❄️ Icefire Ice Blue / Orange Red", "icefire", "#00bfff"),
    ("₿ Bitcoin Gold / Orange", "bitcoin", "#f7931a"),
]

TEMPLATES = [
    ("💎 Szklana płytka 3D (3D Glass Plate)", "3d_glass_plate"),
    ("🔮 Kryształ 3D (3D Cube)", "3d_cube"),
    ("🕹️ Kostka 3D GPU Shader (LAB)", "shader_cube"),
    ("✨ Transparentny / Animowany (Glass)", "glass_shadow"),
    ("🌆 Cyberpunk / Neon", "cyberpunk"),
    ("💻 Terminal / Konsola", "console"),
    ("📐 Kompaktowy", "compact"),
    ("⚪ Minimalistyczny", "minimalist"),
]

SHAPES = [
    ("Zaokrąglony prostokąt", "rounded_rect"),
    ("💎 3D Kryształ (Crystal Prism)", "crystal_prism"),
    ("✨ 3D Kryształowy Blok (Crystal Block)", "crystal_block"),
    ("🔮 Holograficzny Kryształ Demoscenowy", "crystal_hologram"),
    ("💊 Kapsułka (Pill)", "pill"),
    ("🔷 Sześciokąt (Hexagon)", "hexagon"),
    ("⚪ Koło (Circle)", "circle"),
    ("Klasyczny prostokąt", "rect"),
]

SPECTRUM_COLORS = [
    ("Cyan / Green (Domyślny)", "cyan_green"),
    ("Ogień (Fire / Red-Orange)", "fire"),
    ("Fiolet / Magenta (Purple)", "purple"),
    ("Złoto / Bursztyn (Gold)", "gold"),
    ("Matrix Green", "matrix"),
]


def _ct(key, default="", **kwargs):
    try:
        from i18n_engine import _t
        return _t(key, default=default, **kwargs)
    except Exception:
        return default


class LiveCustomizerDialog(QDialog):
    """Niemodalny panel dostosowywania wyglądu w czasie rzeczywistym."""

    def __init__(self, main_window):
        p_widget = main_window if (main_window is not None and isinstance(main_window, QWidget)) else None
        super().__init__(p_widget)
        self.main_win = main_window
        self.config = getattr(main_window, "config", None)
        self._drag_pos = None

        self.setWindowTitle(_ct("customizer.window_title", "⚡ Veritas Live Appearance Customizer"))
        self.setWindowFlags(Qt.Tool | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint)
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.resize(740, 570)

        self._build_ui()
        self._load_current_values()
        try:
            from i18n_engine import I18nEngine
            I18nEngine.get_instance().signals.connect(self._on_language_changed)
        except Exception:
            pass

    def _build_ui(self):
        root_layout = QVBoxLayout(self)
        root_layout.setContentsMargins(6, 6, 6, 6)

        # Kontener ze szklanym tłem
        container = QFrame(self)
        container.setObjectName("live_customizer_container")
        self._chrome_frame = container
        container.setStyleSheet("""
            QFrame#live_customizer_container {
                background: rgba(15, 23, 42, 0.96);
                border: 1.5px solid #00d4ff;
                border-radius: 10px;
            }
            QLabel {
                color: #cbd5e1;
                font-size: 11px;
                background: transparent;
                border: none;
            }
        """)
        c_layout = QVBoxLayout(container)
        c_layout.setContentsMargins(10, 8, 10, 8)
        c_layout.setSpacing(6)

        # Header z tytułem i przyciskiem zamknięcia
        hdr_layout = QHBoxLayout()
        self.lbl_title = QLabel(_ct("customizer.title", "⚡ SZYBKI PANEL WYGLĄDU (LIVE PREVIEW)"))
        self.lbl_title.setStyleSheet("color: #00d4ff; font-weight: bold; font-size: 12px; letter-spacing: 1px; border: none; background: transparent;")
        
        btn_close = QPushButton("✕")
        btn_close.setFixedSize(24, 22)
        btn_close.setCursor(Qt.PointingHandCursor)
        btn_close.setStyleSheet("""
            QPushButton {
                color: #94a3b8;
                background: rgba(255,255,255,0.05);
                border: 1px solid rgba(255,255,255,0.15);
                border-radius: 4px;
                font-weight: bold;
                font-size: 11px;
            }
            QPushButton:hover {
                color: #ffffff;
                background: rgba(239, 68, 68, 0.8);
                border-color: #ef4444;
            }
        """)
        btn_close.clicked.connect(self.close)

        hdr_layout.addWidget(self.lbl_title)
        hdr_layout.addStretch()
        hdr_layout.addWidget(btn_close)
        c_layout.addLayout(hdr_layout)

        # Zakładki
        self.tabs = QTabWidget()
        configure_unclipped_tabs(self.tabs)
        tabs = self.tabs
        tabs.setStyleSheet("""
            QTabWidget::pane {
                border: 1px solid rgba(0, 212, 255, 0.3);
                background: rgba(10, 15, 30, 0.7);
                border-radius: 6px;
            }
            QTabBar::tab {
                background: rgba(30, 41, 59, 0.8);
                color: #94a3b8;
                padding: 5px 12px;
                margin-right: 4px;
                border-top-left-radius: 5px;
                border-top-right-radius: 5px;
                border: 1px solid rgba(255,255,255,0.05);
                font-size: 11px;
                font-weight: bold;
            }
            QTabBar::tab:selected {
                background: rgba(0, 212, 255, 0.2);
                color: #00d4ff;
                border-bottom: 2px solid #00d4ff;
            }
        """)

        # Tab 1: Motywy & Szablony (Kompaktowy dwukolumnowy układ)
        tab_themes = QWidget()
        l_themes_main = QVBoxLayout(tab_themes)
        l_themes_main.setContentsMargins(8, 8, 8, 8)
        l_themes_main.setSpacing(6)

        h_themes_split = QHBoxLayout()
        h_themes_split.setSpacing(10)

        col_left = QVBoxLayout()
        col_left.setSpacing(4)
        col_left.addWidget(self._make_sec_hdr("🎨 KOLORYSTYKA NEONÓW:", "customizer.hdr_neon"))
        self.list_themes = QListWidget()
        self.list_themes.setStyleSheet(self._list_style())
        for name, key, col in NEON_THEMES:
            item = QListWidgetItem(f"■ {_ct('customizer.theme.' + key, name)}")
            item.setData(Qt.UserRole, key)
            item.setForeground(QColor(col))
            self.list_themes.addItem(item)
        self.list_themes.itemClicked.connect(self._on_theme_selected)
        col_left.addWidget(self.list_themes)
        h_themes_split.addLayout(col_left, 1)

        col_right = QVBoxLayout()
        col_right.setSpacing(4)
        col_right.addWidget(self._make_sec_hdr("🔲 SZABLON WIDGETU:", "customizer.hdr_template"))
        self.list_templates = QListWidget()
        self.list_templates.setStyleSheet(self._list_style())
        for name, key in TEMPLATES:
            item = QListWidgetItem(_ct("customizer.tpl." + key, name))
            item.setData(Qt.UserRole, key)
            self.list_templates.addItem(item)
        self.list_templates.itemClicked.connect(self._on_template_selected)
        col_right.addWidget(self.list_templates)
        h_themes_split.addLayout(col_right, 1)

        l_themes_main.addLayout(h_themes_split)
        self.tabs.addTab(tab_themes, _ct("customizer.tab_themes", "🎨 Motywy"))

        # Tab 2: Moduły HUD (Zwarte 2 kolumny bez pustych przestrzeni)
        tab_hud = QWidget()
        l_hud = QVBoxLayout(tab_hud)
        l_hud.setContentsMargins(8, 6, 8, 6)
        l_hud.setSpacing(4)

        self.btn_show_all = QPushButton(_ct("customizer.btn_show_all", "✨ POKAŻ WSZYSTKIE MODUŁY W HUD (ZALECANE)"))
        self.btn_show_all.setCursor(Qt.PointingHandCursor)
        self.btn_show_all.setStyleSheet("""
            QPushButton {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #00d4ff, stop:1 #8b5cf6);
                color: #000000;
                font-weight: bold;
                padding: 4px;
                border-radius: 4px;
                border: none;
                font-size: 10.5px;
            }
            QPushButton:hover {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #38bdf8, stop:1 #a78bfa);
            }
        """)
        self.btn_show_all.clicked.connect(self._show_all_hud_modules)
        l_hud.addWidget(self.btn_show_all)

        scroll_hud = QScrollArea()
        scroll_hud.setWidgetResizable(True)
        scroll_hud.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        scroll_hud.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        scroll_hud.setStyleSheet("""
            QScrollArea { border: none; background: transparent; }
            QScrollArea > QWidget > QWidget { background: transparent; }
            QScrollArea > QWidget { background: transparent; }
        """ + self._scrollbar_style())
        w_hud_inner = QWidget()
        w_hud_inner.setStyleSheet("background: transparent;")
        l_hud_inner = QVBoxLayout(w_hud_inner)
        l_hud_inner.setContentsMargins(2, 2, 2, 2)
        l_hud_inner.setSpacing(3)

        self.hud_checkboxes = {}
        self.hud_items = [
            ("hud_show_dual_chain", "Dwa łańcuchy w 1 linii (XTB && BTC)"),
            ("hud_show_blockheight", "Pojedynczy Blok (BLOCK: #######)"),
            ("hud_show_glyph", "Aktywny Glyph (GLYPH: ...)"),
            ("hud_show_seal", "Pieczęć Veritas Seal ID (SEAL: 0x...)"),
            ("hud_show_pyblock_price", "Cena BTC (L1-B) && Sats/$"),
            ("hud_show_price_blake2b", "Katalog PyBLØCK (sats/XBT) — nie cena szyny XTB"),
            ("hud_show_price_xtb", "Cena XTB (BTCB2/USDT)"),
            ("hud_show_pyblock_fees", "Opłaty transakcyjne (FEES sat/vB)"),
            ("hud_show_pyblock_mempool", "Mempool Transactions && Rozmiar"),
            ("hud_show_pyblock_halving", "Odliczanie do Halvingu (HALVING: ... BLK)"),
            ("hud_show_sovereignty_countdown", "Status węzła / mempoola (Suwerenność)"),
            ("hud_show_weather", "Prognoza Pogody (WEATHER: ...)"),
            ("hud_show_mesh_telemetry", "Telemetria P2P Mesh (eksperymentalna)"),
            ("hud_show_ecm", "Wskaźnik Bezpieczeństwa ECM Dial"),
            ("hud_show_leds", "Wskaźniki LED (SYNC, ACT, DSP)"),
            ("hud_show_swatch", "Zegar Swatch Internet Time (@###)"),
            ("hud_show_watermark", "Znak Wodny Tożsamości i Podpis"),
            ("glass_data_waveform_enabled", "Spektrometr Korektora Dźwięku"),
            ("hud_show_clk_in", "CLK_IN — etykieta zegara na płytce"),
            ("hud_show_l3_data", "L3_DATA — znacznik i ścieżki przy ECM (układ 5555)"),
            ("hud_show_secure_ots", "SECURE_OTS — chip IC OpenTimestamps (układ klasyczny)"),
        ]

        grid_hud = QGridLayout()
        grid_hud.setHorizontalSpacing(14)
        grid_hud.setVerticalSpacing(1)
        for idx, (key, title) in enumerate(self.hud_items):
            cb = QCheckBox(_ct("customizer.hud." + key, title))
            cb.setStyleSheet(self._cb_style())
            cb.stateChanged.connect(lambda state, k=key: self._on_hud_toggle(k, state == Qt.Checked))
            self.hud_checkboxes[key] = cb
            row = idx // 2
            col = idx % 2
            grid_hud.addWidget(cb, row, col)
        l_hud_inner.addLayout(grid_hud)

        # Sekcja Personalizacji Dwóch Łańcuchów (Dual Chain Labels & Colors)
        l_hud_inner.addWidget(self._make_sec_hdr("⛓️ PERSONALIZACJA DWÓCH ŁAŃCUCHÓW (DUAL-CHAIN):", "customizer.hdr_dual_chain"))
        h_chain_row = QHBoxLayout()
        h_chain_row.setSpacing(12)
        
        # Kolumna Łańcucha A
        v_ca = QVBoxLayout()
        v_ca.setSpacing(3)
        
        lbl_ca_name = QLabel("Nazwa / Etykieta Łańcucha A (BIP-110 Blake2b):")
        lbl_ca_name.setStyleSheet("font-weight: bold; color: #94a3b8; font-size: 10px;")
        v_ca.addWidget(lbl_ca_name)
        self.edit_chain_a_name = QLineEdit()
        self.edit_chain_a_name.setPlaceholderText("np. XTB (Blake2b), MAIN...")
        self.edit_chain_a_name.setStyleSheet(self._line_edit_style())
        self.edit_chain_a_name.textChanged.connect(self._on_chain_a_name_changed)
        v_ca.addWidget(self.edit_chain_a_name)
        
        lbl_ca_col = QLabel("Kolor Łańcucha A:")
        lbl_ca_col.setStyleSheet("font-weight: bold; color: #94a3b8; font-size: 10px; margin-top: 2px;")
        v_ca.addWidget(lbl_ca_col)
        h_ca_sub = QHBoxLayout()
        self.combo_chain_a_col = QComboBox()
        self.combo_chain_a_col.setStyleSheet(self._combo_style())
        self._populate_chain_color_combo(self.combo_chain_a_col)
        self.combo_chain_a_col.currentIndexChanged.connect(self._on_chain_a_col_changed)
        self.btn_pick_chain_a = QPushButton("Wybierz...")
        self.btn_pick_chain_a.setStyleSheet(self._btn_pick_style("#00d4ff"))
        self.btn_pick_chain_a.clicked.connect(self._on_pick_custom_chain_a)
        h_ca_sub.addWidget(self.combo_chain_a_col, 1)
        h_ca_sub.addWidget(self.btn_pick_chain_a)
        v_ca.addLayout(h_ca_sub)
        h_chain_row.addLayout(v_ca, 1)
        
        # Kolumna Łańcucha B
        v_cb = QVBoxLayout()
        v_cb.setSpacing(3)
        
        lbl_cb_name = QLabel("Nazwa / Etykieta Łańcucha B (Core SHA-256d):")
        lbl_cb_name.setStyleSheet("font-weight: bold; color: #94a3b8; font-size: 10px;")
        v_cb.addWidget(lbl_cb_name)
        self.edit_chain_b_name = QLineEdit()
        self.edit_chain_b_name.setPlaceholderText("np. BTC (SHA-256d), CORE...")
        self.edit_chain_b_name.setStyleSheet(self._line_edit_style())
        self.edit_chain_b_name.textChanged.connect(self._on_chain_b_name_changed)
        v_cb.addWidget(self.edit_chain_b_name)
        
        lbl_cb_col = QLabel("Kolor Łańcucha B:")
        lbl_cb_col.setStyleSheet("font-weight: bold; color: #94a3b8; font-size: 10px; margin-top: 2px;")
        v_cb.addWidget(lbl_cb_col)
        h_cb_sub = QHBoxLayout()
        self.combo_chain_b_col = QComboBox()
        self.combo_chain_b_col.setStyleSheet(self._combo_style())
        self._populate_chain_color_combo(self.combo_chain_b_col)
        self.combo_chain_b_col.currentIndexChanged.connect(self._on_chain_b_col_changed)
        self.btn_pick_chain_b = QPushButton("Wybierz...")
        self.btn_pick_chain_b.setStyleSheet(self._btn_pick_style("#f5a623"))
        self.btn_pick_chain_b.clicked.connect(self._on_pick_custom_chain_b)
        h_cb_sub.addWidget(self.combo_chain_b_col, 1)
        h_cb_sub.addWidget(self.btn_pick_chain_b)
        v_cb.addLayout(h_cb_sub)
        h_chain_row.addLayout(v_cb, 1)
        
        l_hud_inner.addLayout(h_chain_row)

        # Sekcja personalizacji znaku wodnego (Watermark)
        l_hud_inner.addWidget(self._make_sec_hdr("🎨 PERSONALIZACJA ZNAKU WODNEGO:", "customizer.hdr_watermark"))
        h_wm_row1 = QHBoxLayout()
        h_wm_row1.setSpacing(10)

        # Kolor watermarka
        v_wm_col = QVBoxLayout()
        v_wm_col.setSpacing(2)
        lbl_wmc = QLabel("Kolor tekstu:")
        lbl_wmc.setStyleSheet("font-weight: bold; color: #94a3b8; font-size: 10px;")
        v_wm_col.addWidget(lbl_wmc)
        h_wm_col = QHBoxLayout()
        self.combo_wm_color = QComboBox()
        self.combo_wm_color.setStyleSheet(self._combo_style())
        self.combo_wm_color.addItem("💎 Neonowy Cyjan (#00d4ff)", "neon_cyan")
        self.combo_wm_color.addItem("⚡ Złoty / Bursztynowy (#f5a623)", "gold")
        self.combo_wm_color.addItem("❄️ Lodowa Biel (#ffffff)", "white")
        self.combo_wm_color.addItem("🌌 Błękit Nieba (#38bdf8)", "sky_blue")
        self.combo_wm_color.addItem("🟢 Matrix Zielony (#00ff41)", "green")
        self.combo_wm_color.addItem("🌸 Cyber Magenta (#ff007f)", "magenta")
        self.combo_wm_color.addItem("🔮 Elektryczny Fiolet (#a78bfa)", "electric_violet")
        self.combo_wm_color.addItem("🔥 Karmazynowa Czerwień (#ff3b30)", "crimson")
        self.combo_wm_color.addItem("🌫️ Dyskretny / Ciemny (Ghost Dim)", "dim")
        self.combo_wm_color.addItem("🎨 Zgodny z motywem (Theme)", "theme")
        self.combo_wm_color.addItem("✨ Własny kolor (Custom)...", "custom")
        self.combo_wm_color.currentIndexChanged.connect(self._on_wm_color_changed)
        
        self.btn_pick_wm_col = QPushButton("Wybierz...")
        self.btn_pick_wm_col.setStyleSheet("""
            QPushButton {
                background: #1e293b;
                color: #00d4ff;
                font-weight: bold;
                padding: 3px 6px;
                border-radius: 4px;
                border: 1px solid #334155;
                font-size: 10px;
            }
            QPushButton:hover { background: #334155; border-color: #00d4ff; }
        """)
        self.btn_pick_wm_col.clicked.connect(self._on_pick_custom_wm_color)
        h_wm_col.addWidget(self.combo_wm_color, 1)
        h_wm_col.addWidget(self.btn_pick_wm_col)
        v_wm_col.addLayout(h_wm_col)
        h_wm_row1.addLayout(v_wm_col, 1)

        # Przezroczystość watermarka
        v_wm_op = QVBoxLayout()
        v_wm_op.setSpacing(2)
        lbl_wmop = QLabel("Przezroczystość:")
        lbl_wmop.setStyleSheet("font-weight: bold; color: #94a3b8; font-size: 10px;")
        v_wm_op.addWidget(lbl_wmop)
        h_wm_op = QHBoxLayout()
        self.slider_wm_op = QSlider(Qt.Horizontal)
        self.slider_wm_op.setRange(10, 100)
        self.slider_wm_op.setStyleSheet(self._slider_style())
        self.lbl_wm_op = QLabel("85%")
        self.lbl_wm_op.setStyleSheet("color: #00d4ff; font-weight: bold; font-size: 10.5px;")
        self.slider_wm_op.valueChanged.connect(self._on_wm_op_changed)
        h_wm_op.addWidget(self.slider_wm_op)
        h_wm_op.addWidget(self.lbl_wm_op)
        v_wm_op.addLayout(h_wm_op)
        h_wm_row1.addLayout(v_wm_op, 1)

        l_hud_inner.addLayout(h_wm_row1)

        # Sekcja Cienia / Poświaty Watermarka (Shadow & Glow)
        l_hud_inner.addWidget(self._make_sec_hdr("✨ CIEŃ I POŚWIATA WATERMARKA (SHADOW & GLOW):", "customizer.hdr_wm_shadow"))
        
        h_wm_row2 = QHBoxLayout()
        h_wm_row2.setSpacing(10)

        self.cb_wm_shadow = QCheckBox("Włącz cień / poświatę")
        self.cb_wm_shadow.setStyleSheet(self._cb_style())
        self.cb_wm_shadow.stateChanged.connect(self._on_wm_shadow_toggle)
        h_wm_row2.addWidget(self.cb_wm_shadow)

        self.combo_wm_shadow_style = QComboBox()
        self.combo_wm_shadow_style.setStyleSheet(self._combo_style())
        self.combo_wm_shadow_style.addItem("🌑 Klasyczny cień (Drop Shadow)", "drop_shadow")
        self.combo_wm_shadow_style.addItem("✨ Neonowa poświata (Neon Glow)", "glow")
        self.combo_wm_shadow_style.addItem("🧊 Wytłoczenie 3D (3D Extrude)", "3d_offset")
        self.combo_wm_shadow_style.addItem("🔲 Kontur (Outline Halo)", "outline")
        self.combo_wm_shadow_style.currentIndexChanged.connect(self._on_wm_shadow_style_changed)
        h_wm_row2.addWidget(self.combo_wm_shadow_style, 1)
        l_hud_inner.addLayout(h_wm_row2)

        h_wm_row3 = QHBoxLayout()
        h_wm_row3.setSpacing(10)

        # Kolor cienia
        v_sh_col = QVBoxLayout()
        v_sh_col.setSpacing(2)
        lbl_shcol = QLabel("Kolor efektu:")
        lbl_shcol.setStyleSheet("font-weight: bold; color: #94a3b8; font-size: 10px;")
        v_sh_col.addWidget(lbl_shcol)
        h_wm_sh_col = QHBoxLayout()
        self.combo_wm_shadow_color = QComboBox()
        self.combo_wm_shadow_color.setStyleSheet(self._combo_style())
        self.combo_wm_shadow_color.addItem("🖤 Głęboka czerń (#000000)", "black")
        self.combo_wm_shadow_color.addItem("🎨 Zgodny z motywem (Theme)", "theme")
        self.combo_wm_shadow_color.addItem("💎 Neonowy cyjan (#00d4ff)", "neon_cyan")
        self.combo_wm_shadow_color.addItem("⚡ Złoty / Bursztynowy (#f5a623)", "gold")
        self.combo_wm_shadow_color.addItem("🌸 Cyber Magenta (#ff007f)", "magenta")
        self.combo_wm_shadow_color.addItem("✨ Własny kolor cienia...", "custom")
        self.combo_wm_shadow_color.currentIndexChanged.connect(self._on_wm_shadow_color_changed)
        
        self.btn_pick_wm_sh_col = QPushButton("Zmień...")
        self.btn_pick_wm_sh_col.setStyleSheet("""
            QPushButton {
                background: #1e293b;
                color: #f5a623;
                font-weight: bold;
                padding: 3px 6px;
                border-radius: 4px;
                border: 1px solid #334155;
                font-size: 10px;
            }
            QPushButton:hover { background: #334155; border-color: #f5a623; }
        """)
        self.btn_pick_wm_sh_col.clicked.connect(self._on_pick_custom_wm_shadow_color)
        h_wm_sh_col.addWidget(self.combo_wm_shadow_color, 1)
        h_wm_sh_col.addWidget(self.btn_pick_wm_sh_col)
        v_sh_col.addLayout(h_wm_sh_col)
        h_wm_row3.addLayout(v_sh_col, 1)

        # Moc cienia
        v_sh_op = QVBoxLayout()
        v_sh_op.setSpacing(2)
        lbl_shop = QLabel("Moc efektu (%):")
        lbl_shop.setStyleSheet("font-weight: bold; color: #94a3b8; font-size: 10px;")
        v_sh_op.addWidget(lbl_shop)
        h_wm_sh_op = QHBoxLayout()
        self.slider_wm_sh_op = QSlider(Qt.Horizontal)
        self.slider_wm_sh_op.setRange(0, 100)
        self.slider_wm_sh_op.setStyleSheet(self._slider_style())
        self.lbl_wm_sh_op = QLabel("80%")
        self.lbl_wm_sh_op.setStyleSheet("color: #f5a623; font-weight: bold; font-size: 10.5px;")
        self.slider_wm_sh_op.valueChanged.connect(self._on_wm_shadow_op_changed)
        h_wm_sh_op.addWidget(self.slider_wm_sh_op, 1)
        h_wm_sh_op.addWidget(self.lbl_wm_sh_op)
        v_sh_op.addLayout(h_wm_sh_op)
        h_wm_row3.addLayout(v_sh_op, 1)

        # Przesunięcie
        v_sh_dist = QVBoxLayout()
        v_sh_dist.setSpacing(2)
        lbl_shdst = QLabel("Przesunięcie (px):")
        lbl_shdst.setStyleSheet("font-weight: bold; color: #94a3b8; font-size: 10px;")
        v_sh_dist.addWidget(lbl_shdst)
        h_wm_sh_dist = QHBoxLayout()
        self.slider_wm_sh_dist = QSlider(Qt.Horizontal)
        self.slider_wm_sh_dist.setRange(1, 5)
        self.slider_wm_sh_dist.setStyleSheet(self._slider_style())
        self.lbl_wm_sh_dist = QLabel("1.0px")
        self.lbl_wm_sh_dist.setStyleSheet("color: #f5a623; font-weight: bold; font-size: 10.5px;")
        self.slider_wm_sh_dist.valueChanged.connect(self._on_wm_shadow_dist_changed)
        h_wm_sh_dist.addWidget(self.slider_wm_sh_dist, 1)
        h_wm_sh_dist.addWidget(self.lbl_wm_sh_dist)
        v_sh_dist.addLayout(h_wm_sh_dist)
        h_wm_row3.addLayout(v_sh_dist, 1)

        l_hud_inner.addLayout(h_wm_row3)

        scroll_hud.setWidget(w_hud_inner)
        scroll_hud.viewport().setStyleSheet("background: transparent;")
        l_hud.addWidget(scroll_hud)
        tabs.addTab(tab_hud, _ct("customizer.tab_hud", "🎛️ Moduły HUD"))

        # Tab 3: Audio & Spektrometr
        tab_audio = QWidget()
        l_audio = QVBoxLayout(tab_audio)
        l_audio.setContentsMargins(10, 8, 10, 8)
        l_audio.setSpacing(6)

        # Tryb wizualizacji spektrometru
        l_audio.addWidget(self._make_sec_hdr("📈 TRYB PRACY SPEKTROMETRU:", "customizer.hdr_spec_mode"))
        self.combo_spec_mode = QComboBox()
        self.combo_spec_mode.setStyleSheet(self._combo_style())
        self.combo_spec_mode.addItem("📊 Klasyczne Skaczące Paski Equalizera (Winamp Bars)", "bars")
        self.combo_spec_mode.addItem("🌊 Fala Oscyloskopowa (Oscilloscope Wave)", "wave")
        self.combo_spec_mode.addItem("⭕ Wyłączony (OFF)", "off")
        self.combo_spec_mode.currentIndexChanged.connect(self._on_spec_mode_changed)
        l_audio.addWidget(self.combo_spec_mode)

        h_audio_cbs = QHBoxLayout()
        self.cb_audio_active = QCheckBox("🎵 Włącz Reakcję na Dźwięk (Audio Reactive)")
        self.cb_audio_active.setStyleSheet(self._cb_style(bold=True))
        self.cb_audio_active.stateChanged.connect(self._on_audio_active_toggle)
        h_audio_cbs.addWidget(self.cb_audio_active)

        self.cb_force_synth = QCheckBox("🎹 Wymuś Tryb Syntetyczny (Force Synthetic)")
        self.cb_force_synth.setStyleSheet(self._cb_style())
        self.cb_force_synth.stateChanged.connect(self._on_synth_toggle)
        h_audio_cbs.addWidget(self.cb_force_synth)
        l_audio.addLayout(h_audio_cbs)

        # Czułość spektrometru
        l_audio.addWidget(self._make_sec_hdr("📊 CZUŁOŚĆ SPEKTROMETRU:", "customizer.hdr_spec_sens"))
        h_sens = QHBoxLayout()
        self.slider_sens = QSlider(Qt.Horizontal)
        self.slider_sens.setRange(3, 30)
        self.slider_sens.setStyleSheet(self._slider_style())
        self.lbl_sens = QLabel("1.0x")
        self.lbl_sens.setStyleSheet("color: #00d4ff; font-weight: bold; font-size: 11px;")
        self.slider_sens.valueChanged.connect(self._on_sens_changed)
        h_sens.addWidget(self.slider_sens)
        h_sens.addWidget(self.lbl_sens)
        l_audio.addLayout(h_sens)

        # Wysokość słupków spektrometru (Wysokość tabliczki 3D)
        l_audio.addWidget(self._make_sec_hdr("📏 WYSOKOŚĆ SŁUPKÓW (ROZMIAR TABLICZKI 3D):", "customizer.hdr_spec_height"))
        h_spec_h = QHBoxLayout()
        self.slider_spec_h = QSlider(Qt.Horizontal)
        self.slider_spec_h.setRange(12, 60)
        self.slider_spec_h.setStyleSheet(self._slider_style())
        self.lbl_spec_h = QLabel("25 px")
        self.lbl_spec_h.setStyleSheet("color: #00d4ff; font-weight: bold; font-size: 11px;")
        self.slider_spec_h.valueChanged.connect(self._on_spec_h_changed)
        h_spec_h.addWidget(self.slider_spec_h)
        h_spec_h.addWidget(self.lbl_spec_h)
        l_audio.addLayout(h_spec_h)

        h_audio_row2 = QHBoxLayout()
        h_audio_row2.setSpacing(12)

        # Ilość słupków
        v_bars = QVBoxLayout()
        v_bars.setSpacing(2)
        v_bars.addWidget(self._make_sec_hdr("📶 ILOŚĆ SŁUPKÓW:", "customizer.hdr_spec_bars"))
        self.combo_bars = QComboBox()
        self.combo_bars.setStyleSheet(self._combo_style())
        for count in [16, 24, 32, 48]:
            self.combo_bars.addItem(f"{count} Słupków", count)
        self.combo_bars.currentIndexChanged.connect(self._on_bars_changed)
        v_bars.addWidget(self.combo_bars)
        h_audio_row2.addLayout(v_bars, 1)

        # Kolorystyka spektrometru
        v_spec_col = QVBoxLayout()
        v_spec_col.setSpacing(2)
        v_spec_col.addWidget(self._make_sec_hdr("🎨 PALETA SPEKTROMETRU:", "customizer.hdr_spec_palette"))
        self.combo_spec_color = QComboBox()
        self.combo_spec_color.setStyleSheet(self._combo_style())
        for name, key in SPECTRUM_COLORS:
            self.combo_spec_color.addItem(_ct("customizer.spec." + key, name), key)
        self.combo_spec_color.currentIndexChanged.connect(self._on_spec_color_changed)
        v_spec_col.addWidget(self.combo_spec_color)
        h_audio_row2.addLayout(v_spec_col, 1)

        l_audio.addLayout(h_audio_row2)
        tabs.addTab(tab_audio, _ct("customizer.tab_audio", "🎵 Spektrometr"))

        # Tab 4: Efekty Szklane 3D (Układ dwukolumnowy)
        tab_fx = QWidget()
        l_fx = QVBoxLayout(tab_fx)
        l_fx.setContentsMargins(10, 8, 10, 8)
        l_fx.setSpacing(6)

        l_fx.addWidget(self._make_sec_hdr("✨ INTENSYWNOŚĆ TŁA SZKLANEGO HUD:", "customizer.hdr_intensity"))
        h_int = QHBoxLayout()
        self.slider_intensity = QSlider(Qt.Horizontal)
        self.slider_intensity.setRange(10, 100)
        self.slider_intensity.setStyleSheet(self._slider_style())
        self.lbl_int = QLabel("100%")
        self.lbl_int.setStyleSheet("color: #00d4ff; font-weight: bold; font-size: 11px;")
        self.slider_intensity.valueChanged.connect(self._on_intensity_changed)
        h_int.addWidget(self.slider_intensity)
        h_int.addWidget(self.lbl_int)
        l_fx.addLayout(h_int)

        l_fx.addWidget(self._make_sec_hdr("🔍 SKALA SZKLANEJ PŁYTKI 3D (KÓŁKO MYSZY / SUWAK):", "customizer.hdr_plate_scale"))
        h_scale = QHBoxLayout()
        self.slider_plate_scale = QSlider(Qt.Horizontal)
        self.slider_plate_scale.setRange(50, 350)
        self.slider_plate_scale.setSingleStep(5)
        self.slider_plate_scale.setPageStep(10)
        cur_scale_pct = int(round(float(self.config.get("widget_scale_factor", 1.0) or 1.0) * 100))
        self.slider_plate_scale.setValue(max(50, min(350, cur_scale_pct)))
        self.slider_plate_scale.setStyleSheet(self._slider_style())
        self.lbl_plate_scale = QLabel(f"{self.slider_plate_scale.value()}%")
        self.lbl_plate_scale.setStyleSheet("color: #00d4ff; font-weight: bold; font-size: 11px;")
        self.slider_plate_scale.valueChanged.connect(self._on_plate_scale_changed)
        h_scale.addWidget(self.slider_plate_scale)
        h_scale.addWidget(self.lbl_plate_scale)
        l_fx.addLayout(h_scale)

        l_fx.addWidget(self._make_sec_hdr("↕️ WYSOKOŚĆ DOLNEJ CZĘŚCI (PROPORCJONALNIE / PRZECIĄGNIJ DÓŁ):", "customizer.hdr_lower_h"))
        h_lh = QHBoxLayout()
        self.slider_lower_height = QSlider(Qt.Horizontal)
        self.slider_lower_height.setRange(40, 300)
        self.slider_lower_height.setSingleStep(5)
        self.slider_lower_height.setPageStep(10)
        cur_lh_pct = int(self.config.get("glass_plate_lower_height_pct", 100) or 100)
        self.slider_lower_height.setValue(max(40, min(300, cur_lh_pct)))
        self.slider_lower_height.setStyleSheet(self._slider_style())
        self.lbl_lower_height = QLabel(f"{self.slider_lower_height.value()}%")
        self.lbl_lower_height.setStyleSheet("color: #00d4ff; font-weight: bold; font-size: 11px; min-width: 36px;")
        btn_lh_reset = QPushButton("100%")
        btn_lh_reset.setFixedHeight(22)
        btn_lh_reset.setCursor(Qt.PointingHandCursor)
        btn_lh_reset.setStyleSheet(
            "QPushButton { background: rgba(15, 23, 42, 0.85); color: #94a3b8; border: 1px solid rgba(56, 189, 248, 0.35);"
            " border-radius: 4px; padding: 0 7px; font-size: 10px; font-weight: bold; }"
            "QPushButton:hover { color: #e2e8f0; border-color: #00d4ff; }"
        )
        btn_lh_reset.clicked.connect(lambda: self.slider_lower_height.setValue(100))
        self.slider_lower_height.valueChanged.connect(self._on_lower_height_changed)
        h_lh.addWidget(self.slider_lower_height)
        h_lh.addWidget(self.lbl_lower_height)
        h_lh.addWidget(btn_lh_reset)
        l_fx.addLayout(h_lh)

        l_fx.addWidget(self._make_sec_hdr("🔮 OPCJE EFEKTÓW WIZUALNYCH 3D:", "customizer.hdr_fx"))
        self.fx_checkboxes = {}
        self.fx_items = [
            ("3d_tilt_enabled", "📐 Dynamiczne Nachylenie 3D (3D Tilt)"),
            ("glass_neon_glow_enabled", "💡 Wielowarstwowy Neon Glow"),
            ("glass_tech_grid_enabled", "🕸️ Holograficzna Siatka Cyber (Tech Grid)"),
            ("glass_microcircuitry_enabled", "⚡ Cyfrowe Mikro-ścieżki Płytki"),
            ("water_ripples_enabled", "💧 Interaktywne Fale Wodne (Water Ripples)"),
            ("glass_atmosphere_mist_enabled", "🌫️ Mgiełka Atmosferyczna i Detale Optyczne 3D"),
            ("glass_glossy_reflection_enabled", "✨ Szklany Połysk i Refleksy"),
            ("crt_scanlines_enabled", "📺 Linie Kineskopowe CRT (Scanlines)"),
            ("shadow_3d_enabled", "🌑 Cień Rzucany 3D z Bezwładnością"),
            ("glass_plate_shader_bg_enabled", "🌌 Animowane Tło Shaderowe w Płytce 3D"),
            ("glass_plate_dual_companion", "💎 DUAL: Klasyczna Płytka + Obrotowy Moduł 3D"),
            ("cube_watermark_face_enabled", "🛡️ Wdrukuj Znak Wodny na Ściankach Kostki 3D"),
            ("chain_watermark_overlay_enabled", "🏷️ Wdrukuj Linie Watermarku pod Łańcuchem"),
            ("frame_ripples_enabled", "💧 Kręgi Wody na Rantcie (pod Kursorem)"),
            ("rotation_randomize_knobs", "🎲 Losuj Knoby + Krosownicę przy Rotacji"),
        ]

        # ── Watermark HUD: czcionka + odstępy (sesja /8888) ──
        l_fx.addWidget(self._make_sec_hdr("📝 WATERMARK HUD — CZCIONKA I ODSTĘPY:", "customizer.hdr_wm_font"))
        wm_grid = QGridLayout()
        wm_grid.addWidget(QLabel("Czcionka (pt):"), 0, 0)
        self.dspin_wm_font = QDoubleSpinBox()
        self.dspin_wm_font.setRange(3.0, 14.0)
        self.dspin_wm_font.setSingleStep(0.3)
        self.dspin_wm_font.setDecimals(1)
        self.dspin_wm_font.setValue(float(self.config.get("wm_hud_font_size", 5.3)))
        self.dspin_wm_font.valueChanged.connect(
            lambda v: (self.config.set("wm_hud_font_size", float(v)), self.config.save(),
                       self.main_win.canvas_widget.update()))
        wm_grid.addWidget(self.dspin_wm_font, 0, 1)
        wm_grid.addWidget(QLabel("Odstęp linii (px):"), 1, 0)
        self.dspin_wm_line = QDoubleSpinBox()
        self.dspin_wm_line.setRange(6.0, 24.0)
        self.dspin_wm_line.setSingleStep(0.5)
        self.dspin_wm_line.setDecimals(1)
        self.dspin_wm_line.setValue(float(self.config.get("wm_hud_line_step", 10.5)))
        self.dspin_wm_line.valueChanged.connect(
            lambda v: (self.config.set("wm_hud_line_step", float(v)), self.config.save(),
                       self.main_win.adjust_window_size(),
                       self.main_win.canvas_widget.update()))
        wm_grid.addWidget(self.dspin_wm_line, 1, 1)
        wm_grid.addWidget(QLabel("Odstęp liter (px):"), 2, 0)
        self.dspin_wm_char = QDoubleSpinBox()
        self.dspin_wm_char.setRange(0.0, 4.0)
        self.dspin_wm_char.setSingleStep(0.1)
        self.dspin_wm_char.setDecimals(1)
        self.dspin_wm_char.setValue(float(self.config.get("wm_hud_letter_spacing", 0.0)))
        self.dspin_wm_char.valueChanged.connect(
            lambda v: (self.config.set("wm_hud_letter_spacing", float(v)), self.config.save(),
                       self.main_win.canvas_widget.update()))
        wm_grid.addWidget(self.dspin_wm_char, 2, 1)
        self.cb_wm_auto_fit = QCheckBox("📐 Auto-fit do szerokości")
        self.cb_wm_auto_fit.setStyleSheet(self._cb_style())
        self.cb_wm_auto_fit.setChecked(self.config.get("wm_hud_auto_fit", True))
        self.cb_wm_auto_fit.setToolTip(
            "Automatycznie skaluje czcionkę watermarku tak, aby tekst\n"
            "zawsze wypełniał dostępną szerokość płytki (proporcjonalnie).")
        self.cb_wm_auto_fit.stateChanged.connect(
            lambda st: (self.config.set("wm_hud_auto_fit", st == Qt.Checked), self.config.save(),
                        self.main_win.canvas_widget.update()))
        wm_grid.addWidget(self.cb_wm_auto_fit, 3, 0, 1, 2)
        l_fx.addLayout(wm_grid)

        grid_fx = QGridLayout()
        grid_fx.setHorizontalSpacing(14)
        grid_fx.setVerticalSpacing(2)
        for idx, (key, title) in enumerate(self.fx_items):
            cb = QCheckBox(_ct("customizer.fx." + key, title))
            cb.setStyleSheet(self._cb_style())
            cb.stateChanged.connect(lambda state, k=key: self._on_fx_toggle(k, state == Qt.Checked))
            self.fx_checkboxes[key] = cb
            row = idx // 2
            col = idx % 2
            grid_fx.addWidget(cb, row, col)
        l_fx.addLayout(grid_fx)

        # ── Block FX · Cień HUD · Hover Scale (sesja /7777) — live preview ──
        try:
            import block_fx_engine as _bfx
        except ImportError:
            _bfx = None

        if _bfx is not None:
            l_fx.addWidget(self._make_sec_hdr("⚡ EFEKTY BLOKU (BITCOIN / CORE):", "customizer.hdr_blockfx"))
            fx_grid2 = QGridLayout()
            fx_grid2.setHorizontalSpacing(10)

            def _bf_live():
                self.config.save()
                self.main_win.canvas_widget.update()

            for col, (key, dflt_theme) in enumerate((("a", "lightning"), ("b", "granite"))):
                lbl_c = QLabel("XTB (Blake2b)" if key == "a" else "BTC (SHA-256d)")
                lbl_c.setStyleSheet("color: #f5a623; font-weight: bold; font-size: 10px; border: none; background: transparent;")
                fx_grid2.addWidget(lbl_c, 0, col * 2)

                combo = QComboBox()
                for tk, tp in _bfx.THEME_PALETTES.items():
                    combo.addItem(tp["label"], tk)
                combo.setCurrentIndex(max(0, list(_bfx.THEME_PALETTES.keys()).index(
                    self.config.get(f"blockfx_{key}_theme", dflt_theme)) % combo.count()))
                combo.currentIndexChanged.connect(
                    lambda i, k=key, cb=combo: (self.config.set(f"blockfx_{k}_theme", cb.itemData(i)), _bf_live()))
                setattr(self, f"combo_bf_theme_{key}", combo)

                sp = QSpinBox()
                sp.setRange(1, 5)
                sp.setValue(int(self.config.get(f"blockfx_{key}_complexity", 3)))
                sp.setToolTip("Złożoność wyładowań: 1=prosty .. 5=ultra-realistic")
                sp.valueChanged.connect(lambda v, k=key: (self.config.set(f"blockfx_{k}_complexity", v), _bf_live()))
                setattr(self, f"spin_bf_complexity_{key}", sp)

                fx_grid2.addWidget(combo, 1, col * 2)
                fx_grid2.addWidget(sp, 2, col * 2)

            l_fx.addLayout(fx_grid2)

            l_fx.addWidget(self._make_sec_hdr("🌑 CIEŃ NAPISÓW HUD:", "customizer.hdr_hud_shadow"))
            sh_row = QHBoxLayout()
            self.cb_hud_text_shadow = QCheckBox("Włącz")
            self.cb_hud_text_shadow.setStyleSheet(self._cb_style())
            self.cb_hud_text_shadow.setChecked(self.config.get("hud_text_shadow_enabled", False))
            self.cb_hud_text_shadow.stateChanged.connect(
                lambda st: (self.config.set("hud_text_shadow_enabled", st == Qt.Checked), _bf_live()))
            sh_row.addWidget(self.cb_hud_text_shadow)

            from PyQt5.QtWidgets import QDial
            self.dial_hud_shadow = QDial()
            self.dial_hud_shadow.setRange(0, 359)
            self.dial_hud_shadow.setValue(int(self.config.get("hud_text_shadow_angle", 135)) % 360)
            self.dial_hud_shadow.setFixedSize(38, 38)
            self.dial_hud_shadow.setNotchesVisible(True)
            self.dial_hud_shadow.setToolTip("Kierunek cienia (0-359°)")
            self.dial_hud_shadow.valueChanged.connect(
                lambda v: (self.config.set("hud_text_shadow_angle", v), _bf_live()))
            sh_row.addWidget(self.dial_hud_shadow)

            self.spin_hud_shadow_dist = QSpinBox()
            self.spin_hud_shadow_dist.setRange(1, 10)
            self.spin_hud_shadow_dist.setValue(int(self.config.get("hud_text_shadow_distance", 2)))
            self.spin_hud_shadow_dist.setToolTip("Dystans cienia (px)")
            self.spin_hud_shadow_dist.valueChanged.connect(
                lambda v: (self.config.set("hud_text_shadow_distance", v), _bf_live()))
            sh_row.addWidget(self.spin_hud_shadow_dist)

            self.cb_hud_shadow_sync = QCheckBox("Sync z watermarkiem")
            self.cb_hud_shadow_sync.setStyleSheet(self._cb_style())
            self.cb_hud_shadow_sync.setChecked(self.config.get("hud_text_shadow_sync_watermark", True))
            self.cb_hud_shadow_sync.stateChanged.connect(
                lambda st: (self.config.set("hud_text_shadow_sync_watermark", st == Qt.Checked), _bf_live()))
            sh_row.addWidget(self.cb_hud_shadow_sync)
            sh_row.addStretch()
            l_fx.addLayout(sh_row)

            l_fx.addWidget(self._make_sec_hdr("🔍 PŁYNNE SKALOWANIE HOVER (MIN ↔ MAX):", "customizer.hdr_hover"))
            hov_row = QHBoxLayout()
            self.cb_hover_scale = QCheckBox("Włącz")
            self.cb_hover_scale.setStyleSheet(self._cb_style())
            self.cb_hover_scale.setChecked(self.config.get("hover_scale_enabled", False))
            self.cb_hover_scale.stateChanged.connect(
                lambda st: (self.config.set("hover_scale_enabled", st == Qt.Checked), _bf_live(),
                            self.main_win.adjust_window_size()))
            hov_row.addWidget(self.cb_hover_scale)

            self.dspin_hover_min = QDoubleSpinBox()
            self.dspin_hover_min.setRange(0.5, 1.5)
            self.dspin_hover_min.setSingleStep(0.05)
            self.dspin_hover_min.setValue(float(self.config.get("hover_scale_min", 1.0)))
            self.dspin_hover_min.setToolTip("Skala minimalna (bez hover)")
            self.dspin_hover_min.valueChanged.connect(
                lambda v: (self.config.set("hover_scale_min", float(v)), _bf_live(),
                           self.main_win.adjust_window_size()))
            hov_row.addWidget(QLabel("Min:"))
            hov_row.addWidget(self.dspin_hover_min)

            self.dspin_hover_max = QDoubleSpinBox()
            self.dspin_hover_max.setRange(1.0, 3.0)
            self.dspin_hover_max.setSingleStep(0.05)
            self.dspin_hover_max.setValue(float(self.config.get("hover_scale_max", 1.2)))
            self.dspin_hover_max.setToolTip("Skala maksymalna (hover)")
            self.dspin_hover_max.valueChanged.connect(
                lambda v: (self.config.set("hover_scale_max", float(v)), _bf_live(),
                           self.main_win.adjust_window_size()))
            hov_row.addWidget(QLabel("Max:"))
            hov_row.addWidget(self.dspin_hover_max)
            hov_row.addStretch()
            l_fx.addLayout(hov_row)

        tabs.addTab(tab_fx, _ct("customizer.tab_fx", "🔮 Efekty 3D"))

        tab_screensaver = self._build_tab_screensaver()
        tabs.addTab(tab_screensaver, _ct("customizer.tab_screensaver", "🌌 Wygaszacz"))

        c_layout.addWidget(tabs)
        root_layout.addWidget(container)
        self.apply_theme_stylesheet()

    def apply_theme_stylesheet(self):
        tokens = ui_theme_tokens(self.config)
        self._theme_tokens = tokens
        remap_inline_stylesheets(self, tokens)
        frame = getattr(self, "_chrome_frame", None)
        if frame is not None:
            frame.setStyleSheet(f"""
            QFrame#live_customizer_container {{
                background: {tokens["bg_dialog"]};
                border: 1.5px solid {tokens["accent"]};
                border-radius: 10px;
            }}
            QLabel {{
                color: #cbd5e1;
                font-size: 11px;
                background: transparent;
                border: none;
            }}
            """)

    def _load_current_values(self):
        # 1. Motyw
        curr_theme = self.config.get("glass_neon_theme", "veritas")
        for i in range(self.list_themes.count()):
            item = self.list_themes.item(i)
            if item.data(Qt.UserRole) == curr_theme:
                self.list_themes.setCurrentItem(item)
                break

        # 2. Szablon
        curr_tpl = self.config.get("widget_template", "3d_glass_plate")
        known_tpl = {self.list_templates.item(i).data(Qt.UserRole) for i in range(self.list_templates.count())}
        if curr_tpl not in known_tpl:
            curr_tpl = "3d_glass_plate"
        for i in range(self.list_templates.count()):
            item = self.list_templates.item(i)
            if item.data(Qt.UserRole) == curr_tpl:
                self.list_templates.setCurrentItem(item)
                break

        # 3. Checkboxy HUD & Watermark
        for key, cb in self.hud_checkboxes.items():
            default_on = key not in ("hud_show_market_layer", "hud_show_price_blake2b", "hud_show_pyblock_fees")
            val = self.config.get(key, default_on)
            cb.setChecked(bool(val))

        # Nazwy i Kolory Łańcuchów A i B
        name_a = self.config.get("hud_chain_a_label", "XTB (Blake2b)")
        self.edit_chain_a_name.blockSignals(True)
        self.edit_chain_a_name.setText(name_a)
        self.edit_chain_a_name.blockSignals(False)

        name_b = self.config.get("hud_chain_b_label", "BTC (SHA-256d)")
        self.edit_chain_b_name.blockSignals(True)
        self.edit_chain_b_name.setText(name_b)
        self.edit_chain_b_name.blockSignals(False)

        ca_col = self.config.get("chain_a_color", "theme")
        idx_ca = self.combo_chain_a_col.findData(ca_col)
        if idx_ca >= 0:
            self.combo_chain_a_col.setCurrentIndex(idx_ca)
        elif str(ca_col).startswith("#"):
            idx_cust = self.combo_chain_a_col.findData("custom")
            if idx_cust >= 0:
                self.combo_chain_a_col.setCurrentIndex(idx_cust)
                
        cb_col = self.config.get("chain_b_color", "theme")
        idx_cb = self.combo_chain_b_col.findData(cb_col)
        if idx_cb >= 0:
            self.combo_chain_b_col.setCurrentIndex(idx_cb)
        elif str(cb_col).startswith("#"):
            idx_cust = self.combo_chain_b_col.findData("custom")
            if idx_cust >= 0:
                self.combo_chain_b_col.setCurrentIndex(idx_cust)

        wm_col = self.config.get("hud_watermark_color", "neon_cyan")
        idx_wm = self.combo_wm_color.findData(wm_col)
        if idx_wm >= 0:
            self.combo_wm_color.setCurrentIndex(idx_wm)
        elif str(wm_col).startswith("#"):
            idx_cust = self.combo_wm_color.findData("custom")
            if idx_cust >= 0:
                self.combo_wm_color.setCurrentIndex(idx_cust)

        wm_op = self.config.get("hud_watermark_opacity", 85)
        self.slider_wm_op.setValue(wm_op)
        self.lbl_wm_op.setText(f"{wm_op}%")

        # Cień i poświata watermarka
        wm_sh_on = bool(self.config.get("hud_watermark_shadow_enabled", True))
        self.cb_wm_shadow.setChecked(wm_sh_on)

        wm_sh_style = self.config.get("hud_watermark_shadow_style", "drop_shadow")
        idx_sh_style = self.combo_wm_shadow_style.findData(wm_sh_style)
        if idx_sh_style >= 0:
            self.combo_wm_shadow_style.setCurrentIndex(idx_sh_style)

        wm_sh_col = self.config.get("hud_watermark_shadow_color", "black")
        idx_sh_col = self.combo_wm_shadow_color.findData(wm_sh_col)
        if idx_sh_col >= 0:
            self.combo_wm_shadow_color.setCurrentIndex(idx_sh_col)

        wm_sh_op = self.config.get("hud_watermark_shadow_opacity", 80)
        self.slider_wm_sh_op.setValue(wm_sh_op)
        self.lbl_wm_sh_op.setText(f"{wm_sh_op}%")

        wm_sh_dist = int(round(float(self.config.get("hud_watermark_shadow_offset_x", 1.0))))
        self.slider_wm_sh_dist.setValue(max(1, min(5, wm_sh_dist)))
        self.lbl_wm_sh_dist.setText(f"{wm_sh_dist}.0px")

        # 4. Audio
        spec_mode = self.config.get("spectrum_visual_mode", "bars")
        idx_mode = self.combo_spec_mode.findData(spec_mode)
        if idx_mode >= 0:
            self.combo_spec_mode.setCurrentIndex(idx_mode)

        self.cb_audio_active.setChecked(bool(self.config.get("audio_reactive_enabled", True)))
        self.cb_force_synth.setChecked(bool(self.config.get("force_synthetic_audio", False)))
        
        sens = float(self.config.get("spectrum_sensitivity", 1.0))
        self.slider_sens.setValue(int(sens * 10))
        self.lbl_sens.setText(f"{sens:.1f}x")

        bar_h = int(self.config.get("spectrum_bar_height", 25))
        self.slider_spec_h.setValue(bar_h)
        self.lbl_spec_h.setText(f"{bar_h} px")

        bars = self.config.get("spectrum_bar_count", 32)
        idx = self.combo_bars.findData(bars)
        if idx >= 0:
            self.combo_bars.setCurrentIndex(idx)

        spec_col = self.config.get("spectrum_color_scheme", "cyan_green")
        idx_col = self.combo_spec_color.findData(spec_col)
        if idx_col >= 0:
            self.combo_spec_color.setCurrentIndex(idx_col)

        # 5. Efekty
        intensity = self.config.get("hud_3d_plate_intensity", 100)
        self.slider_intensity.setValue(intensity)
        self.lbl_int.setText(f"{intensity}%")

        if hasattr(self, "slider_plate_scale"):
            scale_pct = int(round(float(self.config.get("widget_scale_factor", 1.0) or 1.0) * 100))
            self.slider_plate_scale.blockSignals(True)
            self.slider_plate_scale.setValue(max(50, min(350, scale_pct)))
            self.slider_plate_scale.blockSignals(False)
            self.lbl_plate_scale.setText(f"{self.slider_plate_scale.value()}%")

        if hasattr(self, "slider_lower_height"):
            lh_pct = int(self.config.get("glass_plate_lower_height_pct", 100) or 100)
            self.slider_lower_height.blockSignals(True)
            self.slider_lower_height.setValue(max(40, min(300, lh_pct)))
            self.slider_lower_height.blockSignals(False)
            self.lbl_lower_height.setText(f"{self.slider_lower_height.value()}%")

        for key, cb in self.fx_checkboxes.items():
            val = self.config.get(key, True)
            cb.setChecked(bool(val))

        self._load_screensaver_values()

    def _build_tab_screensaver(self) -> QWidget:
        tab_screensaver = QWidget()
        scroll_ss = QScrollArea()
        scroll_ss.setWidgetResizable(True)
        scroll_ss.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        scroll_ss.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        scroll_ss.setStyleSheet("""
            QScrollArea { border: none; background: transparent; }
            QScrollArea > QWidget > QWidget { background: transparent; }
            QScrollArea > QWidget { background: transparent; }
        """ + self._scrollbar_style())

        w_ss_inner = QWidget()
        w_ss_inner.setStyleSheet("background: transparent;")
        l_ss = QVBoxLayout(w_ss_inner)
        l_ss.setContentsMargins(10, 8, 10, 8)
        l_ss.setSpacing(8)

        # 1. Główny przycisk uruchomienia i konfigurator Win11
        l_ss.addWidget(self._make_sec_hdr("🚀 SZYBKI START WYGASZACZA:", "customizer.hdr_ss_action"))
        h_ss_btns = QHBoxLayout()
        h_ss_btns.setSpacing(8)

        self.btn_launch_ss = QPushButton("▶ URUCHOM WYGASZACZ TERAZ (F11)")
        self.btn_launch_ss.setCursor(Qt.PointingHandCursor)
        self.btn_launch_ss.setStyleSheet(self._btn_action_style(primary=True))
        self.btn_launch_ss.clicked.connect(self._on_launch_screensaver_clicked)
        h_ss_btns.addWidget(self.btn_launch_ss, 3)

        self.btn_cfg_ss = QPushButton("⚙️ Konfigurator Win11...")
        self.btn_cfg_ss.setCursor(Qt.PointingHandCursor)
        self.btn_cfg_ss.setStyleSheet(self._btn_action_style(primary=False))
        self.btn_cfg_ss.clicked.connect(self._on_open_screensaver_win_config)
        h_ss_btns.addWidget(self.btn_cfg_ss, 2)

        l_ss.addLayout(h_ss_btns)

        # 2. Automatyczny start i czas bezczynności
        l_ss.addWidget(self._make_sec_hdr("⏳ AUTOMATYCZNY START (IDLE AUTO-START):", "customizer.hdr_ss_idle"))
        self.cb_ss_enabled = QCheckBox("Włącz automatyczny wygaszacz po bezczynności systemu")
        self.cb_ss_enabled.setStyleSheet(self._cb_style(bold=True))
        self.cb_ss_enabled.stateChanged.connect(self._on_ss_enabled_toggled)
        l_ss.addWidget(self.cb_ss_enabled)

        h_idle_row = QHBoxLayout()
        h_idle_row.setSpacing(8)
        lbl_idle_title = QLabel("Czas bezczynności do startu:")
        lbl_idle_title.setStyleSheet("color: #94a3b8; font-size: 11px;")
        h_idle_row.addWidget(lbl_idle_title)

        self.combo_ss_idle = QComboBox()
        self.combo_ss_idle.setStyleSheet(self._combo_style())
        for mins in [1, 2, 3, 5, 10, 15, 30, 60]:
            label = f"{mins} min" if mins != 5 else f"{mins} min (Zalecane)"
            self.combo_ss_idle.addItem(label, mins)
        self.combo_ss_idle.currentIndexChanged.connect(self._on_ss_idle_mins_changed)
        h_idle_row.addWidget(self.combo_ss_idle, 1)
        h_idle_row.addStretch()
        l_ss.addLayout(h_idle_row)

        # 3. Master Bank 256 presetów i tryb odtwarzania
        l_ss.addWidget(self._make_sec_hdr("🔮 MASTER BANK PRESETÓW GPU (256 SHADERÓW):", "customizer.hdr_ss_presets"))

        self.bg_ss_mode = QButtonGroup(self)
        self.radio_ss_cycle = QRadioButton("🔄 Cykliczna rotacja wszystkich 268 presetów (145 BPM)")
        self.radio_ss_cycle.setStyleSheet(self._radio_style())
        self.radio_ss_specific = QRadioButton("🎯 Wybrany pojedynczy preset z Master Banku:")
        self.radio_ss_specific.setStyleSheet(self._radio_style())
        self.bg_ss_mode.addButton(self.radio_ss_cycle, 0)
        self.bg_ss_mode.addButton(self.radio_ss_specific, 1)
        self.radio_ss_cycle.toggled.connect(self._on_ss_mode_changed)
        self.radio_ss_specific.toggled.connect(self._on_ss_mode_changed)

        l_ss.addWidget(self.radio_ss_cycle)
        l_ss.addWidget(self.radio_ss_specific)

        # Combo z 256 presetami
        self.combo_ss_preset = QComboBox()
        self.combo_ss_preset.setStyleSheet(self._combo_style())
        self._populate_screensaver_presets()
        self.combo_ss_preset.currentIndexChanged.connect(self._on_ss_preset_selected)
        l_ss.addWidget(self.combo_ss_preset)

        # Czas rotacji (interwał)
        h_rot_row = QHBoxLayout()
        h_rot_row.setSpacing(8)
        lbl_rot_title = QLabel("Czas rotacji pojedynczego presetu:")
        lbl_rot_title.setStyleSheet("color: #94a3b8; font-size: 11px;")
        h_rot_row.addWidget(lbl_rot_title)

        self.combo_ss_interval = QComboBox()
        self.combo_ss_interval.setStyleSheet(self._combo_style())
        for sec in [10, 15, 20, 30, 45, 60, 90, 120, 300]:
            label = f"{sec} sek" if sec != 30 else f"{sec} sek (Domyślny)"
            self.combo_ss_interval.addItem(label, sec)
        self.combo_ss_interval.currentIndexChanged.connect(self._on_ss_interval_changed)
        h_rot_row.addWidget(self.combo_ss_interval, 1)
        h_rot_row.addStretch()
        l_ss.addLayout(h_rot_row)

        # 4. Telemetria i Audio
        l_ss.addWidget(self._make_sec_hdr("🎛️ NAKŁADKA TELEMETRYCZNA I AUDIO 145 BPM:", "customizer.hdr_ss_sync"))
        self.cb_ss_hud = QCheckBox("Pokazuj nakładkę telemetryczną HUD w wygaszaczu (Dwa Łańcuchy, Swatch .beat)")
        self.cb_ss_hud.setStyleSheet(self._cb_style())
        self.cb_ss_hud.stateChanged.connect(self._on_ss_hud_toggled)
        l_ss.addWidget(self.cb_ss_hud)

        self.cb_ss_audio = QCheckBox("Reaktywność na muzykę trance 145 BPM (Sub-bass, Kick, Synth sweeps)")
        self.cb_ss_audio.setStyleSheet(self._cb_style())
        self.cb_ss_audio.stateChanged.connect(self._on_ss_audio_toggled)
        l_ss.addWidget(self.cb_ss_audio)

        # 5. Skróty klawiszowe (Legend Card)
        card_shortcuts = QFrame()
        card_shortcuts.setStyleSheet("""
            QFrame {
                background: rgba(10, 20, 35, 0.7);
                border: 1px solid rgba(0, 212, 255, 0.25);
                border-radius: 6px;
                padding: 6px;
            }
            QLabel {
                font-size: 10px;
                color: #94a3b8;
                border: none;
                background: transparent;
            }
        """)
        l_card = QVBoxLayout(card_shortcuts)
        l_card.setContentsMargins(8, 6, 8, 6)
        l_card.setSpacing(3)
        lbl_sc_title = QLabel("⌨️ SKRÓTY KLAWISZOWE W WYGASZACZU:")
        lbl_sc_title.setStyleSheet("font-weight: bold; color: #00d4ff; font-size: 10px;")
        l_card.addWidget(lbl_sc_title)
        l_card.addWidget(QLabel("• [F11] lub [Esc] — Uruchom / Zamknij pełnoekranowy wygaszacz"))
        l_card.addWidget(QLabel("• [← / →] — Poprzedni / Następny preset (z płynnym cross-fade)"))
        l_card.addWidget(QLabel("• [Spacja] — Pauza / Wznowienie cyklicznej rotacji"))
        l_card.addWidget(QLabel("• [H] — Włącz / Ukryj nakładkę telemetryczną HUD"))
        l_card.addWidget(QLabel("• [P] — Tryb Picture-in-Picture (okienko podglądu)"))
        l_ss.addWidget(card_shortcuts)

        l_ss.addStretch()

        scroll_ss.setWidget(w_ss_inner)
        layout_ss = QVBoxLayout(tab_screensaver)
        layout_ss.setContentsMargins(0, 0, 0, 0)
        layout_ss.addWidget(scroll_ss)

        return tab_screensaver

    def _populate_screensaver_presets(self):
        self.combo_ss_preset.clear()
        try:
            from shader_presets import PRESETS
            from screensaver import ShaderPresetManager
            for name in list(PRESETS.keys()):
                cat = ShaderPresetManager.infer_category(name)
                self.combo_ss_preset.addItem(f"[{cat[:3].upper()}] {name}", name)
        except Exception as e:
            logging.warning(f"Failed to populate screensaver presets: {e}")
            for i in range(1, 257):
                self.combo_ss_preset.addItem(f"Preset #{i}", f"Preset #{i}")

    def _load_screensaver_values(self):
        if not hasattr(self, "cb_ss_enabled") or not self.config:
            return

        # 1. Enabled
        ss_enabled = bool(self.config.get("screensaver_enabled", False))
        self.cb_ss_enabled.blockSignals(True)
        self.cb_ss_enabled.setChecked(ss_enabled)
        self.cb_ss_enabled.blockSignals(False)

        # 2. Idle minutes
        idle_mins = int(self.config.get("screensaver_idle_minutes", 5))
        idx_idle = self.combo_ss_idle.findData(idle_mins)
        if idx_idle >= 0:
            self.combo_ss_idle.blockSignals(True)
            self.combo_ss_idle.setCurrentIndex(idx_idle)
            self.combo_ss_idle.blockSignals(False)

        # 3. Mode
        mode = self.config.get("screensaver_preset_mode", "cycle")
        self.radio_ss_cycle.blockSignals(True)
        self.radio_ss_specific.blockSignals(True)
        if mode == "specific":
            self.radio_ss_specific.setChecked(True)
            self.combo_ss_preset.setEnabled(True)
        else:
            self.radio_ss_cycle.setChecked(True)
            self.combo_ss_preset.setEnabled(False)
        self.radio_ss_cycle.blockSignals(False)
        self.radio_ss_specific.blockSignals(False)

        # 4. Specific preset
        cur_preset = self.config.get("screensaver_specific_preset", "1. Cyber Hologram")
        idx_preset = self.combo_ss_preset.findData(cur_preset)
        if idx_preset >= 0:
            self.combo_ss_preset.blockSignals(True)
            self.combo_ss_preset.setCurrentIndex(idx_preset)
            self.combo_ss_preset.blockSignals(False)

        # 5. Interval
        interval_sec = int(self.config.get("screensaver_cycle_interval_sec", 30))
        idx_int = self.combo_ss_interval.findData(interval_sec)
        if idx_int >= 0:
            self.combo_ss_interval.blockSignals(True)
            self.combo_ss_interval.setCurrentIndex(idx_int)
            self.combo_ss_interval.blockSignals(False)

        # 6. HUD
        ss_hud = bool(self.config.get("screensaver_show_hud", True))
        self.cb_ss_hud.blockSignals(True)
        self.cb_ss_hud.setChecked(ss_hud)
        self.cb_ss_hud.blockSignals(False)

        # 7. Audio
        ss_audio = bool(self.config.get("screensaver_audio_reactive", True))
        self.cb_ss_audio.blockSignals(True)
        self.cb_ss_audio.setChecked(ss_audio)
        self.cb_ss_audio.blockSignals(False)

    def _on_launch_screensaver_clicked(self):
        self.close()
        if hasattr(self.main_win, "toggle_screensaver"):
            self.main_win.toggle_screensaver()

    def _on_open_screensaver_win_config(self):
        try:
            from screensaver import VeritasScreensaverConfigDialog
            dlg = VeritasScreensaverConfigDialog(self, config=self.config)
            if dlg.exec_():
                self._load_screensaver_values()
        except Exception as e:
            logging.warning(f"Failed to open Screensaver Win11 Config Dialog: {e}")

    def _on_ss_enabled_toggled(self, state):
        val = (state == Qt.Checked)
        if self.config:
            self.config.set("screensaver_enabled", val)
            self.config.save()

    def _on_ss_idle_mins_changed(self, idx):
        mins = self.combo_ss_idle.itemData(idx)
        if mins is not None and self.config:
            self.config.set("screensaver_idle_minutes", int(mins))
            self.config.save()

    def _on_ss_mode_changed(self):
        is_specific = self.radio_ss_specific.isChecked()
        mode = "specific" if is_specific else "cycle"
        if self.config:
            self.config.set("screensaver_preset_mode", mode)
            self.config.save()
        self.combo_ss_preset.setEnabled(is_specific)

    def _on_ss_preset_selected(self, idx):
        preset_name = self.combo_ss_preset.itemData(idx)
        if preset_name and self.config:
            self.config.set("screensaver_specific_preset", str(preset_name))
            self.config.save()
            if hasattr(self.main_win, "screensaver_manager") and self.main_win.screensaver_manager:
                sm = self.main_win.screensaver_manager
                if sm.is_active() and sm.active_window:
                    sm.active_window.apply_preset(preset_name)

    def _on_ss_interval_changed(self, idx):
        sec = self.combo_ss_interval.itemData(idx)
        if sec is not None and self.config:
            self.config.set("screensaver_cycle_interval_sec", int(sec))
            self.config.save()

    def _on_ss_hud_toggled(self, state):
        val = (state == Qt.Checked)
        if self.config:
            self.config.set("screensaver_show_hud", val)
            self.config.save()
        if hasattr(self.main_win, "screensaver_manager") and self.main_win.screensaver_manager:
            sm = self.main_win.screensaver_manager
            if sm.is_active() and sm.active_window and hasattr(sm.active_window, "hud_overlay"):
                sm.active_window.hud_overlay.setVisible(val)

    def _on_ss_audio_toggled(self, state):
        val = (state == Qt.Checked)
        if self.config:
            self.config.set("screensaver_audio_reactive", val)
            self.config.save()

    def _on_theme_selected(self, item):
        theme_key = item.data(Qt.UserRole)
        self.config.set("glass_neon_theme", theme_key)
        self.config.save()
        self.apply_theme_stylesheet()
        self.main_win.canvas_widget.update()

    def _on_template_selected(self, item):
        tpl_key = item.data(Qt.UserRole)
        self.main_win.set_widget_template(tpl_key)
        self.apply_theme_stylesheet()

    def _show_all_hud_modules(self):
        for key, cb in self.hud_checkboxes.items():
            cb.setChecked(True)
            self.config.set(key, True)
        self.config.save()
        self.main_win.canvas_widget.update()

    def _on_hud_toggle(self, key, checked):
        if key == "hud_show_price_xtb":
            from pyblock_quote import enable_xtb_market_quote
            enable_xtb_market_quote(self.config, checked)
        else:
            self.config.set(key, checked)
        if key == "hud_show_pyblock_price":
            self.config.set("hud_show_price_core", checked)
        self.config.save()
        if hasattr(self.main_win, "adjust_window_size"):
            self.main_win.adjust_window_size()
        self.main_win.canvas_widget.update()

    def _populate_chain_color_combo(self, combo):
        combo.addItem("🎨 Zgodny z motywem (Theme Auto)", "theme")
        combo.addItem("💎 Neonowy Cyjan (#00d4ff)", "neon_cyan")
        combo.addItem("⚡ Złoty / Bursztynowy (#f5a623)", "gold")
        combo.addItem("🌸 Cyber Magenta (#ff007f)", "magenta")
        combo.addItem("🟢 Matrix Zielony (#00ff41)", "green")
        combo.addItem("🔮 Elektryczny Fiolet (#a855f7)", "violet")
        combo.addItem("🔥 Neonowy Pomarańcz (#ff5722)", "orange")
        combo.addItem("🍋 Kwasowa Limonka (#ccff00)", "lime")
        combo.addItem("❄️ Lodowa Biel (#ffffff)", "white")
        combo.addItem("🌌 Błękit Nieba (#38bdf8)", "sky_blue")
        combo.addItem("✨ Własny kolor (Custom)...", "custom")

    def _btn_pick_style(self, accent_hex="#00d4ff"):
        return f"""
            QPushButton {{
                background: #1e293b;
                color: {accent_hex};
                font-weight: bold;
                padding: 3px 6px;
                border-radius: 4px;
                border: 1px solid #334155;
                font-size: 10px;
            }}
            QPushButton:hover {{ background: #334155; border-color: {accent_hex}; }}
        """

    def _on_chain_a_name_changed(self, text):
        self.config.set("hud_chain_a_label", text)
        self.config.save()
        self.main_win.canvas_widget.update()

    def _on_chain_b_name_changed(self, text):
        self.config.set("hud_chain_b_label", text)
        self.config.save()
        self.main_win.canvas_widget.update()

    def _on_chain_a_col_changed(self, idx):
        col = self.combo_chain_a_col.itemData(idx)
        if col == "custom":
            self._on_pick_custom_chain_a()
            return
        self.config.set("chain_a_color", col)
        self.config.save()
        self.main_win.canvas_widget.update()

    def _on_pick_custom_chain_a(self):
        curr = self.config.get("chain_a_color_custom", "#00d4ff")
        init_c = QColor(curr) if QColor(curr).isValid() else QColor(0, 212, 255)
        color = QColorDialog.getColor(init_c, self, "Wybierz własny kolor Łańcucha A (BITCOIN Blake2b)")
        if color.isValid():
            hex_c = color.name()
            self.config.set("chain_a_color", "custom")
            self.config.set("chain_a_color_custom", hex_c)
            self.config.save()
            idx = self.combo_chain_a_col.findData("custom")
            if idx >= 0:
                self.combo_chain_a_col.blockSignals(True)
                self.combo_chain_a_col.setCurrentIndex(idx)
                self.combo_chain_a_col.blockSignals(False)
            self.main_win.canvas_widget.update()

    def _on_chain_b_col_changed(self, idx):
        col = self.combo_chain_b_col.itemData(idx)
        if col == "custom":
            self._on_pick_custom_chain_b()
            return
        self.config.set("chain_b_color", col)
        self.config.save()
        self.main_win.canvas_widget.update()

    def _on_pick_custom_chain_b(self):
        curr = self.config.get("chain_b_color_custom", "#f5a623")
        init_c = QColor(curr) if QColor(curr).isValid() else QColor(245, 166, 35)
        color = QColorDialog.getColor(init_c, self, "Wybierz własny kolor Łańcucha B (CORE SHA-256d)")
        if color.isValid():
            hex_c = color.name()
            self.config.set("chain_b_color", "custom")
            self.config.set("chain_b_color_custom", hex_c)
            self.config.save()
            idx = self.combo_chain_b_col.findData("custom")
            if idx >= 0:
                self.combo_chain_b_col.blockSignals(True)
                self.combo_chain_b_col.setCurrentIndex(idx)
                self.combo_chain_b_col.blockSignals(False)
            self.main_win.canvas_widget.update()

    def _on_wm_color_changed(self, idx):
        col = self.combo_wm_color.itemData(idx)
        if col == "custom":
            self._on_pick_custom_wm_color()
            return
        self.config.set("hud_watermark_color", col)
        self.config.save()
        self.main_win.canvas_widget.update()

    def _on_pick_custom_wm_color(self):
        curr = self.config.get("hud_watermark_custom_color", "#00d4ff")
        init_c = QColor(curr) if QColor(curr).isValid() else QColor(0, 212, 255)
        color = QColorDialog.getColor(init_c, self, "Wybierz własny kolor znaku wodnego (Watermark)")
        if color.isValid():
            hex_c = color.name()
            self.config.set("hud_watermark_color", hex_c)
            self.config.set("hud_watermark_custom_color", hex_c)
            self.config.save()
            idx_cust = self.combo_wm_color.findData("custom")
            if idx_cust >= 0:
                self.combo_wm_color.blockSignals(True)
                self.combo_wm_color.setCurrentIndex(idx_cust)
                self.combo_wm_color.blockSignals(False)
            self.main_win.canvas_widget.update()

    def _on_wm_op_changed(self, val):
        self.lbl_wm_op.setText(f"{val}%")
        self.config.set("hud_watermark_opacity", val)
        self.config.save()
        self.main_win.canvas_widget.update()

    def _on_wm_shadow_toggle(self, state):
        enabled = (state == Qt.Checked)
        self.config.set("hud_watermark_shadow_enabled", enabled)
        self.config.save()
        self.main_win.canvas_widget.update()

    def _on_wm_shadow_style_changed(self, idx):
        style = self.combo_wm_shadow_style.itemData(idx)
        self.config.set("hud_watermark_shadow_style", style)
        self.config.save()
        self.main_win.canvas_widget.update()

    def _on_wm_shadow_color_changed(self, idx):
        col = self.combo_wm_shadow_color.itemData(idx)
        if col == "custom":
            self._on_pick_custom_wm_shadow_color()
            return
        self.config.set("hud_watermark_shadow_color", col)
        self.config.save()
        self.main_win.canvas_widget.update()

    def _on_pick_custom_wm_shadow_color(self):
        curr = self.config.get("hud_watermark_shadow_custom_color", "#000000")
        init_c = QColor(curr) if QColor(curr).isValid() else QColor(0, 0, 0)
        color = QColorDialog.getColor(init_c, self, "Wybierz kolor cienia znaku wodnego")
        if color.isValid():
            hex_c = color.name()
            self.config.set("hud_watermark_shadow_color", hex_c)
            self.config.set("hud_watermark_shadow_custom_color", hex_c)
            self.config.save()
            idx_cust = self.combo_wm_shadow_color.findData("custom")
            if idx_cust >= 0:
                self.combo_wm_shadow_color.blockSignals(True)
                self.combo_wm_shadow_color.setCurrentIndex(idx_cust)
                self.combo_wm_shadow_color.blockSignals(False)
            self.main_win.canvas_widget.update()

    def _on_wm_shadow_op_changed(self, val):
        self.lbl_wm_sh_op.setText(f"{val}%")
        self.config.set("hud_watermark_shadow_opacity", val)
        self.config.save()
        self.main_win.canvas_widget.update()

    def _on_wm_shadow_dist_changed(self, val):
        self.lbl_wm_sh_dist.setText(f"{val}.0px")
        self.config.set("hud_watermark_shadow_offset_x", float(val))
        self.config.set("hud_watermark_shadow_offset_y", float(val))
        self.config.save()
        self.main_win.canvas_widget.update()

    def _on_spec_mode_changed(self, idx):
        mode = self.combo_spec_mode.itemData(idx)
        self.config.set("spectrum_visual_mode", mode)
        if mode == "off":
            self.main_win.toggle_audio_reactivity(False)
            self.cb_audio_active.blockSignals(True)
            self.cb_audio_active.setChecked(False)
            self.cb_audio_active.blockSignals(False)
        else:
            self.main_win.toggle_audio_reactivity(True)
            self.cb_audio_active.blockSignals(True)
            self.cb_audio_active.setChecked(True)
            self.cb_audio_active.blockSignals(False)
        self.config.save()
        if hasattr(self.main_win, "adjust_window_size"):
            self.main_win.adjust_window_size()
        self.main_win.canvas_widget.update()

    def _on_audio_active_toggle(self, state):
        enabled = (state == Qt.Checked)
        if hasattr(self.main_win, "toggle_audio_reactivity"):
            self.main_win.toggle_audio_reactivity(enabled)
        if not enabled:
            self.config.set("spectrum_visual_mode", "off")
            idx_off = self.combo_spec_mode.findData("off")
            if idx_off >= 0:
                self.combo_spec_mode.blockSignals(True)
                self.combo_spec_mode.setCurrentIndex(idx_off)
                self.combo_spec_mode.blockSignals(False)
        else:
            curr_mode = self.config.get("spectrum_visual_mode", "bars")
            if curr_mode == "off":
                curr_mode = "bars"
                self.config.set("spectrum_visual_mode", "bars")
            idx_m = self.combo_spec_mode.findData(curr_mode)
            if idx_m >= 0:
                self.combo_spec_mode.blockSignals(True)
                self.combo_spec_mode.setCurrentIndex(idx_m)
                self.combo_spec_mode.blockSignals(False)
        self.config.save()
        if hasattr(self.main_win, "adjust_window_size"):
            self.main_win.adjust_window_size()
        self.main_win.canvas_widget.update()

    def _on_synth_toggle(self, state):
        enabled = (state == Qt.Checked)
        self.config.set("force_synthetic_audio", enabled)
        self.config.save()
        if hasattr(self.main_win, "audio_engine") and self.main_win.audio_engine:
            self.main_win.audio_engine.force_synthetic = enabled
        self.main_win.canvas_widget.update()

    def _on_sens_changed(self, val):
        sens = val / 10.0
        self.lbl_sens.setText(f"{sens:.1f}x")
        self.config.set("spectrum_sensitivity", sens)
        self.config.save()
        self.main_win.canvas_widget.update()

    def _on_spec_h_changed(self, val):
        self.lbl_spec_h.setText(f"{val} px")
        self.config.set("spectrum_bar_height", val)
        self.config.save()
        if hasattr(self.main_win, "adjust_window_size"):
            self.main_win.adjust_window_size()
        self.main_win.canvas_widget.update()

    def _on_bars_changed(self, idx):
        bars = self.combo_bars.itemData(idx)
        self.config.set("spectrum_bar_count", bars)
        self.config.save()
        self.main_win.canvas_widget.update()

    def _on_spec_color_changed(self, idx):
        col = self.combo_spec_color.itemData(idx)
        self.config.set("spectrum_color_scheme", col)
        self.config.save()
        self.main_win.canvas_widget.update()

    def _on_intensity_changed(self, val):
        self.lbl_int.setText(f"{val}%")
        self.config.set("hud_3d_plate_intensity", val)
        self.config.save()
        self.main_win.canvas_widget.update()

    def _on_plate_scale_changed(self, val):
        self.lbl_plate_scale.setText(f"{val}%")
        scale = round(val / 100.0, 2)
        if hasattr(self.main_win, "set_widget_scale"):
            self.main_win.set_widget_scale(scale)
        else:
            self.config.set("widget_scale_factor", scale)
            self.config.save()
            if hasattr(self.main_win, "adjust_window_size"):
                self.main_win.adjust_window_size()
            self.main_win.canvas_widget.update()

    def _on_lower_height_changed(self, val):
        self.lbl_lower_height.setText(f"{val}%")
        if hasattr(self.main_win, "set_glass_plate_lower_height_pct"):
            self.main_win.set_glass_plate_lower_height_pct(int(val), save=True)
        else:
            self.config.set("glass_plate_lower_height_pct", int(val))
            self.config.save()
            if hasattr(self.main_win, "adjust_window_size"):
                self.main_win.adjust_window_size()
            self.main_win.canvas_widget.update()

    def _on_fx_toggle(self, key, checked):
        self.config.set(key, checked)
        self.config.save()
        self.main_win.canvas_widget.update()

    def _make_sec_hdr(self, text, i18n_key=None):
        shown = _ct(i18n_key, text) if i18n_key else text
        lbl = QLabel(shown)
        lbl.setStyleSheet("color: #94a3b8; font-weight: bold; font-size: 10px; letter-spacing: 0.5px; border: none; background: transparent; margin-top: 4px;")
        if i18n_key:
            if not hasattr(self, "_i18n_hdrs"):
                self._i18n_hdrs = []
            self._i18n_hdrs.append((lbl, i18n_key, text))
        return lbl

    def _on_language_changed(self, _lang=None):
        self.retranslate_ui()

    def retranslate_ui(self):
        """Odświeża napisy customizera po zmianie języka (7 locale JSON)."""
        if hasattr(self, "lbl_title"):
            self.lbl_title.setText(_ct("customizer.title", "⚡ SZYBKI PANEL WYGLĄDU (LIVE PREVIEW)"))
        self.setWindowTitle(_ct("customizer.window_title", "⚡ Veritas Live Appearance Customizer"))
        if hasattr(self, "btn_show_all"):
            self.btn_show_all.setText(_ct("customizer.btn_show_all", "✨ POKAŻ WSZYSTKIE MODUŁY W HUD (ZALECANE)"))
        if hasattr(self, "tabs"):
            mapping = [
                (0, "customizer.tab_themes", "🎨 Motywy"),
                (1, "customizer.tab_hud", "🎛️ Moduły HUD"),
                (2, "customizer.tab_audio", "🎵 Spektrometr"),
                (3, "customizer.tab_fx", "🔮 Efekty 3D"),
                (4, "customizer.tab_screensaver", "🌌 Wygaszacz"),
            ]
            for idx, key, default in mapping:
                if idx < self.tabs.count():
                    self.tabs.setTabText(idx, _ct(key, default))
        for lbl, key, default in getattr(self, "_i18n_hdrs", []):
            try:
                lbl.setText(_ct(key, default))
            except RuntimeError:
                pass
        for key, title in getattr(self, "hud_items", []):
            cb = self.hud_checkboxes.get(key)
            if cb is not None:
                cb.setText(_ct("customizer.hud." + key, title))
        for key, title in getattr(self, "fx_items", []):
            cb = self.fx_checkboxes.get(key)
            if cb is not None:
                cb.setText(_ct("customizer.fx." + key, title))
        if hasattr(self, "list_themes"):
            for i in range(self.list_themes.count()):
                item = self.list_themes.item(i)
                key = item.data(Qt.UserRole)
                default = next((n for n, k, _c in NEON_THEMES if k == key), key)
                item.setText(f"■ {_ct('customizer.theme.' + str(key), default)}")
        if hasattr(self, "list_templates"):
            for i in range(self.list_templates.count()):
                item = self.list_templates.item(i)
                key = item.data(Qt.UserRole)
                default = next((n for n, k in TEMPLATES if k == key), key)
                item.setText(_ct("customizer.tpl." + str(key), default))
        if hasattr(self, "combo_spec_color"):
            for i in range(self.combo_spec_color.count()):
                key = self.combo_spec_color.itemData(i)
                default = next((n for n, k in SPECTRUM_COLORS if k == key), "")
                if key:
                    self.combo_spec_color.setItemText(i, _ct("customizer.spec." + str(key), default))

    def _scrollbar_style(self):
        # FIX (UX): bez tego paski przewijania spadały do domyślnego jasnego
        # stylu systemowego, kontrastując z ciemnym neonowym motywem panelu.
        return """
            QScrollBar:vertical {
                background: rgba(10, 15, 30, 0.6);
                width: 10px;
                margin: 0px;
                border-radius: 5px;
            }
            QScrollBar::handle:vertical {
                background: rgba(0, 212, 255, 0.5);
                min-height: 24px;
                border-radius: 5px;
            }
            QScrollBar::handle:vertical:hover {
                background: rgba(0, 212, 255, 0.8);
            }
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
                height: 0px;
                border: none;
                background: none;
            }
            QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {
                background: none;
            }
        """

    def _list_style(self):
        return """
            QListWidget {
                background: rgba(10, 15, 30, 0.8);
                border: 1px solid rgba(255,255,255,0.1);
                border-radius: 6px;
                color: #ffffff;
                font-size: 11px;
                padding: 4px;
            }
            QListWidget::item {
                padding: 6px;
                border-radius: 4px;
            }
            QListWidget::item:hover {
                background: rgba(0, 212, 255, 0.15);
            }
            QListWidget::item:selected {
                background: rgba(0, 212, 255, 0.3);
                border: 1px solid #00d4ff;
                font-weight: bold;
            }
        """ + self._scrollbar_style()

    def _cb_style(self, bold=False):
        fw = "bold" if bold else "normal"
        return f"""
            QCheckBox {{
                color: #e2e8f0;
                font-size: 11px;
                font-weight: {fw};
                border: none;
                background: transparent;
                spacing: 8px;
            }}
            QCheckBox::indicator {{
                width: 16px;
                height: 16px;
                border-radius: 3px;
                border: 1px solid rgba(148, 163, 184, 0.5);
                background: rgba(0, 0, 0, 0.4);
            }}
            QCheckBox::indicator:hover {{
                border: 1px solid #00d4ff;
            }}
            QCheckBox::indicator:checked {{
                background: #00d4ff;
                border: 1px solid #ffffff;
                image: none;
            }}
        """

    def _slider_style(self):
        return """
            QSlider::groove:horizontal {
                height: 6px;
                background: rgba(255,255,255,0.1);
                border-radius: 3px;
            }
            QSlider::sub-page:horizontal {
                background: #00d4ff;
                border-radius: 3px;
            }
            QSlider::handle:horizontal {
                width: 14px;
                height: 14px;
                margin-top: -4px;
                margin-bottom: -4px;
                border-radius: 7px;
                background: #ffffff;
                border: 1px solid #00d4ff;
            }
        """

    def _combo_style(self):
        return """
            QComboBox {
                background: rgba(10, 15, 30, 0.8);
                color: #ffffff;
                border: 1px solid rgba(0, 212, 255, 0.4);
                border-radius: 4px;
                padding: 4px 8px;
                font-size: 11px;
            }
            QComboBox QAbstractItemView {
                background: #0f172a;
                color: #ffffff;
                selection-background-color: #00d4ff;
                selection-color: #000000;
            }
        """

    def _line_edit_style(self):
        return """
            QLineEdit {
                background: rgba(10, 15, 30, 0.85);
                color: #ffffff;
                border: 1px solid rgba(0, 212, 255, 0.4);
                border-radius: 4px;
                padding: 4px 8px;
                font-size: 11px;
                font-weight: bold;
            }
            QLineEdit:focus {
                border: 1px solid #00d4ff;
                background: rgba(15, 23, 42, 0.95);
            }
        """

    def _btn_action_style(self, primary=False):
        if primary:
            return """
                QPushButton {
                    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                                                stop:0 #005f73, stop:1 #0a9396);
                    color: #ffffff;
                    font-weight: bold;
                    font-size: 11px;
                    border: 1.5px solid #00ffd4;
                    border-radius: 6px;
                    padding: 8px 14px;
                }
                QPushButton:hover {
                    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                                                stop:0 #0a9396, stop:1 #94d2bd);
                    color: #050a15;
                    border: 1.5px solid #ffffff;
                }
                QPushButton:pressed {
                    background: #003845;
                }
            """
        else:
            return """
                QPushButton {
                    background: rgba(15, 23, 42, 0.85);
                    color: #94a3b8;
                    font-size: 11px;
                    border: 1px solid rgba(148, 163, 184, 0.35);
                    border-radius: 6px;
                    padding: 6px 12px;
                }
                QPushButton:hover {
                    background: rgba(30, 41, 59, 0.95);
                    color: #00ffd4;
                    border: 1px solid #00ffd4;
                }
                QPushButton:pressed {
                    background: #0b1120;
                }
            """

    def _radio_style(self):
        return """
            QRadioButton {
                color: #e2e8f0;
                font-size: 11px;
                background: transparent;
                border: none;
                spacing: 8px;
            }
            QRadioButton::indicator {
                width: 14px;
                height: 14px;
                border-radius: 7px;
                border: 1px solid rgba(148, 163, 184, 0.5);
                background: rgba(0, 0, 0, 0.4);
            }
            QRadioButton::indicator:hover {
                border: 1px solid #00d4ff;
            }
            QRadioButton::indicator:checked {
                background: #00d4ff;
                border: 2px solid #ffffff;
            }
        """

    def mousePressEvent(self, event: QMouseEvent):
        if event.button() == Qt.LeftButton:
            self._drag_pos = event.globalPos() - self.frameGeometry().topLeft()
            event.accept()

    def mouseMoveEvent(self, event: QMouseEvent):
        if event.buttons() == Qt.LeftButton and self._drag_pos is not None:
            self.move(event.globalPos() - self._drag_pos)
            event.accept()
