# -*- coding: utf-8 -*-
"""
Veritas Timechain Widget — Screen Capture & Pillow Watermarking Engine
"""
import os
import sys
import base64
import time
import datetime
import logging
import threading
import platform
import re
from typing import Any, Dict, List, Optional, Tuple, Callable

from PIL import Image, ImageDraw, ImageFont
from timechain_config import _OPTIONAL_DEPENDENCIES
try:
    import veritas_engine as ve
except ImportError:
    ve = None

try:
    import veritas_core as _vc
    _RUST_CORE_AVAILABLE = True
except ImportError:
    try:
        import os, sys
        _rust_target = os.path.join(os.path.dirname(__file__), "crates", "veritas_core", "target", "release")
        if os.path.exists(_rust_target) and _rust_target not in sys.path:
            sys.path.insert(0, _rust_target)
        import veritas_core as _vc
        _RUST_CORE_AVAILABLE = True
    except Exception:
        _vc = None
        _RUST_CORE_AVAILABLE = False

# Imports for optional libraries
if _OPTIONAL_DEPENDENCIES['mss']:
    import mss

if _OPTIONAL_DEPENDENCIES['cv2']:
    import cv2

if _OPTIONAL_DEPENDENCIES['numpy']:
    import numpy as np

if _OPTIONAL_DEPENDENCIES['qrcode']:
    import qrcode

# Import timestamping logic
import timestamp_engine as tse

_RESOLVED_FONT_PATH_CACHE: Optional[str] = None
_RESOLVED_PDF_FONT_NAME_CACHE: Dict[bool, str] = {}

def _get_pdf_unicode_font(bold: bool = True) -> str:
    """FIX: _stamp_pdf() używał na sztywno wbudowanej czcionki 'Helvetica-Bold',
    która w ReportLab obsługuje WYŁĄCZNIE kodowanie Latin-1. Polskie znaki
    diakrytyczne (ą/ć/ę/ł/ń/ó/ś/ź/ż) lub symbole Unicode (🔱, ⚡) w znaku wodnym
    rzucały UnicodeEncodeError przy can.drawString(), przerywając stemplowanie
    PDF (istniał już częściowy obejście tylko dla symbolu ₿, ale nic więcej).
    Rejestrujemy prawdziwą czcionkę TrueType z pełnym wsparciem UTF-8 (ten sam
    zestaw ścieżek co dla znaku wodnego PIL) i zwracamy jej nazwę do
    can.setFont(). W najgorszym razie (brak jakiejkolwiek czcionki TTF w
    systemie) wracamy do Helvetica-Bold / Helvetica — wywołujący musi wtedy sam
    sanityzować tekst do Latin-1, żeby uniknąć crasha."""
    bold_key = bool(bold)
    if bold_key in _RESOLVED_PDF_FONT_NAME_CACHE:
        return _RESOLVED_PDF_FONT_NAME_CACHE[bold_key]

    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont

    font_names = [
        "DejaVuSans-Bold.ttf" if bold_key else "DejaVuSans.ttf",
        "LiberationSans-Bold.ttf" if bold_key else "LiberationSans-Regular.ttf",
        "Ubuntu-B.ttf" if bold_key else "Ubuntu-R.ttf",
        "arialbd.ttf" if bold_key else "arial.ttf",
    ]
    if platform.system() == "Linux":
        font_names.extend([
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold_key else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf" if bold_key else "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
        ])
    elif platform.system() == "Darwin":
        font_names.insert(0, "Helvetica")
    elif platform.system() == "Windows":
        sys_root = os.environ.get('SystemRoot', 'C:\\Windows')
        font_names.append(os.path.join(sys_root, "Fonts", "arialbd.ttf" if bold_key else "arial.ttf"))

    reg_name = "TCWidgetUnicodeFont-Bold" if bold_key else "TCWidgetUnicodeFont"
    for name in font_names:
        try:
            pdfmetrics.registerFont(TTFont(reg_name, name))
            _RESOLVED_PDF_FONT_NAME_CACHE[bold_key] = reg_name
            return reg_name
        except Exception:
            continue

    if platform.system() == "Linux":
        try:
            import glob
            for path in glob.glob("/usr/share/fonts/**/*.ttf", recursive=True):
                try:
                    pdfmetrics.registerFont(TTFont(reg_name, path))
                    _RESOLVED_PDF_FONT_NAME_CACHE[bold_key] = reg_name
                    return reg_name
                except Exception:
                    continue
        except Exception:
            pass

    logging.warning("Nie znaleziono żadnej czcionki TTF do stemplowania PDF — wracam do Helvetica (tylko Latin-1, znaki spoza tego zakresu trzeba samodzielnie zsanityzować).")
    fallback = "Helvetica-Bold" if bold_key else "Helvetica"
    _RESOLVED_PDF_FONT_NAME_CACHE[bold_key] = fallback
    return fallback

class PillowWatermarkEngine:
    """Klasa odpowiedzialna za generowanie i nakładanie znaków wodnych na obrazy."""
    
    @staticmethod
    def create_rotated_text_stamp(text: str, font: ImageFont.ImageFont, angle: float, color: Tuple[int, ...], shadow_config: Dict) -> Image.Image:
        """Tworzy przezroczysty obrazek ze stemplowanym tekstem, obrócony o zadany kąt."""
        dummy_draw = ImageDraw.Draw(Image.new('RGBA', (1, 1)))
        bbox = dummy_draw.textbbox((0, 0), text, font=font)
        text_w, text_h = bbox[2] - bbox[0], bbox[3] - bbox[1]
        
        margin = int(max(text_w, text_h) * 0.5)
        canvas_size = (text_w + margin * 2, text_h + margin * 2)
        
        txt_img = Image.new('RGBA', canvas_size, (0, 0, 0, 0))
        draw = ImageDraw.Draw(txt_img)
        
        # Rysowanie cienia
        if shadow_config.get('use'):
            sx = canvas_size[0] // 2 + shadow_config['offset']
            sy = canvas_size[1] // 2 + shadow_config['offset']
            draw.text((sx, sy), text, font=font, fill=shadow_config['color'], anchor="mm")
            
        # Rysowanie tekstu właściwego
        draw.text((canvas_size[0] // 2, canvas_size[1] // 2), text, font=font, fill=color, anchor="mm")
        
        # Obrót obrazu tekstu
        rotated = txt_img.rotate(angle, expand=True, resample=Image.Resampling.BICUBIC)
        return rotated.crop(rotated.getbbox())

    @staticmethod
    def add_watermark(image: Image.Image, config: Any, watermark_text: str, current_glyph: str, blockheight: int, blockhash: str, seal_id: str) -> Image.Image:
        """
        Nakłada znak wodny na obraz Pillow na podstawie konfiguracji i wyrenderowanego tekstu.
        """
        base = image.convert("RGBA")
        style = config.get("watermark_style", "tiled")
        opacity = int(2.55 * config.get("watermark_opacity", 30))

        # Obsługa kodu QR jako znaku wodnego
        if style == "qrcode":
            if not _OPTIONAL_DEPENDENCIES['qrcode']:
                logging.error("Styl 'Kod QR' wymaga biblioteki 'qrcode'.")
                return image.convert("RGB")
            
            # Tworzenie uproszczonej wersji konfiguracji do kodu QR bez dynamicznych sekund
            lines = watermark_text.split('\n')
            clean_lines = [re.sub(r'\s*([|]|\b(ss|s|SSS|SS|S)\b)\s*', '', line).strip() for line in lines]
            qr_content = "\n".join(clean_lines)
            
            size = config.get("watermark_qr_code_size", 150)
            if config.get("watermark_auto_scale", True):
                size = max(50, int(min(base.width, base.height) * 0.15))
            
            qr = qrcode.QRCode(version=1, error_correction=qrcode.constants.ERROR_CORRECT_L, box_size=10, border=1)
            qr.add_data(qr_content)
            qr.make(fit=True)
            qr_img = qr.make_image(fill_color="black", back_color="white").convert('L')
            
            qr_rgba = Image.new('RGBA', qr_img.size)
            qr_rgba.putdata([(0, 0, 0, opacity) if p == 0 else (0, 0, 0, 0) for p in qr_img.getdata()])
            
            padding = 10
            position = config.get("watermark_qr_position", "center")
            pos_map = {
                "center": ((base.width - size) // 2, (base.height - size) // 2),
                "top-left": (padding, padding), 
                "top-right": (base.width - size - padding, padding),
                "bottom-left": (padding, base.height - size - padding),
                "bottom-right": (base.width - size - padding, base.height - size - padding)
            }
            x, y = pos_map.get(position, pos_map["center"])
            
            resized_qr = qr_rgba.resize((size, size), Image.Resampling.NEAREST)
            base.paste(resized_qr, (x, y), resized_qr)
            return base.convert("RGB")

        # Przygotowanie tekstu znaku wodnego
        active_lines = []
        for i, line in enumerate(watermark_text.split('\n')):
            if config.get(f"watermark_include_line{i+1}", True) and line.strip():
                active_lines.append(line)
        if not active_lines:
            return image.convert("RGB")
        full_text = "\n".join(active_lines)

        # Ustalanie wymiarów i parametrów rysowania
        font_size, angle, spacing = 0, 0, 0
        if config.get("watermark_auto_scale", True):
            diagonal = (image.width**2 + image.height**2)**0.5
            aspect_ratio = image.width / image.height if image.height > 0 else 1
            font_size = max(10, int(diagonal / 70))
            clamped_ratio = max(0.5, min(aspect_ratio, 2.5))
            angle = 65 - (((clamped_ratio - 0.5) / 2.0) * 40)
            spacing = max(50, int(diagonal / 5))
        else:
            font_size = max(12, int(image.height / 50))
            angle = config.get("watermark_angle", 30)
            spacing = max(150, int(image.width / 5))

        # Wybór czcionki systemowej
        def get_font(size):
            global _RESOLVED_FONT_PATH_CACHE
            if _RESOLVED_FONT_PATH_CACHE:
                if _RESOLVED_FONT_PATH_CACHE == "DEFAULT":
                    return ImageFont.load_default()
                try:
                    return ImageFont.truetype(_RESOLVED_FONT_PATH_CACHE, size)
                except OSError:
                    pass

            font_names = [
                "LiberationSans-Regular.ttf",
                "DejaVuSans.ttf",
                "Ubuntu-R.ttf",
                "arial.ttf",
                "Segoe UI.ttf"
            ]
            if platform.system() == "Linux":
                font_names.extend([
                    "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
                    "/usr/share/fonts/truetype/ubuntu/Ubuntu-R.ttf",
                    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
                    "/usr/share/fonts/truetype/liberation/LiberationMono-Regular.ttf",
                    "/usr/share/fonts/truetype/freefont/FreeSans.ttf",
                    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
                ])
            elif platform.system() == "Darwin":
                font_names.insert(0, "Helvetica.ttc")
            elif platform.system() == "Windows":
                sys_root = os.environ.get('SystemRoot', 'C:\\Windows')
                font_names.extend([
                    os.path.join(sys_root, "Fonts", "arial.ttf"),
                    os.path.join(sys_root, "Fonts", "segoeui.ttf"),
                    os.path.join(sys_root, "Fonts", "tahoma.ttf"),
                    os.path.join(sys_root, "Fonts", "consola.ttf")
                ])
                font_names.insert(0, "arial.ttf")
                
            for name in font_names:
                try: 
                    f = ImageFont.truetype(name, size)
                    _RESOLVED_FONT_PATH_CACHE = name
                    return f
                except OSError: 
                    continue
                    
            # Ostateczny dynamiczny fallback na Linuxie - znajdź dowolny .ttf
            if platform.system() == "Linux":
                import glob
                for path in glob.glob("/usr/share/fonts/**/*.ttf", recursive=True):
                    try:
                        f = ImageFont.truetype(path, size)
                        _RESOLVED_FONT_PATH_CACHE = path
                        return f
                    except OSError:
                        continue
                        
            _RESOLVED_FONT_PATH_CACHE = "DEFAULT"
            return ImageFont.load_default()
        
        font = get_font(font_size)

        # Ustawienia cienia
        shadow_config = {
            'use': config.get("watermark_use_shadow", False), 
            'offset': max(1, int(font_size / 20)), 
            'color': (0, 0, 0, opacity)
        }
        try:
            hex_color = config.get("outline_color", "#333333").lstrip('#')
            rgb_shadow = tuple(int(hex_color[j:j+2], 16) for j in (0, 2, 4))
            shadow_config['color'] = (*rgb_shadow, opacity)
        except Exception as e:
            logging.debug(f"Nie udało się sparsować outline_color, używam domyślnego: {e}")
            
        main_color = (200, 200, 200, opacity)

        if style == "tiled":
            # Styl kafelkowy
            hypotenuse = int((base.width**2 + base.height**2)**0.5)
            canvas_dim = hypotenuse + max(base.width, base.height)
            
            stamp = PillowWatermarkEngine.create_rotated_text_stamp(full_text, font, 0, main_color, shadow_config)
            
            tiled_layer = Image.new('RGBA', (canvas_dim, canvas_dim), (0, 0, 0, 0))
            cx, cy = canvas_dim // 2, canvas_dim // 2
            
            steps_x = (canvas_dim // 2) // spacing + 1
            steps_y = (canvas_dim // 2) // spacing + 1
            
            for dx in range(-steps_x, steps_x + 1):
                for dy in range(-steps_y, steps_y + 1):
                    px = cx + dx * spacing - stamp.width // 2
                    py = cy + dy * spacing - stamp.height // 2
                    tiled_layer.paste(stamp, (px, py), stamp)
            
            rotated_layer = tiled_layer.rotate(angle, resample=Image.Resampling.BICUBIC)
            
            left = (rotated_layer.width - base.width) // 2
            top = (rotated_layer.height - base.height) // 2
            base.alpha_composite(rotated_layer, (0, 0), (left, top, left + base.width, top + base.height))

        else:
            # Style pojedyncze / aranżowane
            stamp = PillowWatermarkEngine.create_rotated_text_stamp(full_text, font, angle if style != "vertical" else 0, main_color, shadow_config)
            positions = []
            
            if style == "single":
                if config.get("watermark_auto_scale", True):
                    bbox = ImageDraw.Draw(Image.new('RGBA', (1, 1))).textbbox((0, 0), max(active_lines, key=len), font=font)
                    text_width = bbox[2] - bbox[0]
                    if text_width > 0:
                        scale_factor = (base.width * 0.9) / text_width
                        if scale_factor < 1:
                            font = get_font(int(font_size * scale_factor))
                            stamp = PillowWatermarkEngine.create_rotated_text_stamp(full_text, font, angle, main_color, shadow_config)
                positions.append(((base.width - stamp.width) // 2, (base.height - stamp.height) // 2))
            
            elif style == "vertical":
                count = config.get("watermark_arranged_count", 5)
                total_h = count * stamp.height + (count - 1) * (stamp.height * 0.5)
                start_y = (base.height - total_h) / 2
                center_x = (base.width - stamp.width) / 2
                for i in range(count):
                    positions.append((center_x, int(start_y + i * (stamp.height * 1.5))))

            elif style == "arranged":
                grid_map = {1: [4], 3: [0, 4, 8], 5: [0, 2, 4, 6, 8], 7: [0, 2, 3, 4, 5, 6, 8]}
                indices = grid_map.get(config.get("watermark_arranged_count", 5), [4])
                
                cell_w, cell_h = base.width / 3, base.height / 3
                for i in indices:
                    row, col = divmod(i, 3)
                    cx = (col + 0.5) * cell_w
                    cy = (row + 0.5) * cell_h
                    positions.append((int(cx - stamp.width / 2), int(cy - stamp.height / 2)))
            
            if _RUST_CORE_AVAILABLE and _vc is not None and hasattr(_vc, "py_simd_alpha_blend_inplace") and positions:
                try:
                    overlay = Image.new("RGBA", base.size, (0, 0, 0, 0))
                    for x, y in positions:
                        overlay.paste(stamp, (int(x), int(y)), stamp)
                    base_ba = bytearray(base.tobytes())
                    _vc.py_simd_alpha_blend_inplace(base_ba, overlay.tobytes(), 1.0)
                    return Image.frombytes("RGBA", base.size, bytes(base_ba)).convert("RGB")
                except Exception:
                    pass

            for x, y in positions:
                base.paste(stamp, (int(x), int(y)), stamp)

        return base.convert("RGB")


def _get_screen_for_physical_point(x: int, y: int):
    try:
        from PyQt5.QtWidgets import QApplication
        app = QApplication.instance()
        if app:
            for s in app.screens():
                dpr = s.devicePixelRatioF()
                geom = s.geometry()
                px = geom.x() * dpr
                py = geom.y() * dpr
                pw = geom.width() * dpr
                ph = geom.height() * dpr
                if px <= x <= px + pw and py <= y <= py + ph:
                    return s
            return app.primaryScreen()
    except Exception as e:
        logging.debug(f"Nie udało się wykryć ekranu dla punktu: {e}")
    return None


class CaptureManager:
    """Zarządza asynchronicznymi zadaniami zrzutów ekranu, wideo, GIF oraz stemplowania plików."""
    
    def __init__(self, config: Any,
                 get_watermark_text_func: Callable[[], str],
                 get_data_snapshot_func: Callable[[], Dict[str, Any]],
                 get_current_glyph_func: Callable[[], str],
                 get_current_seal_id_func: Callable[[], str],
                 on_success_func: Callable[[str, str], None],
                 on_error_func: Callable[[str], None],
                 on_progress_func: Callable[[int, int, str], None],
                 on_pre_capture_func: Optional[Callable[[], None]] = None,
                 on_post_capture_func: Optional[Callable[[], None]] = None):
        
        self.config = config
        self.get_watermark_text = get_watermark_text_func
        self.get_data_snapshot = get_data_snapshot_func
        self.get_current_glyph = get_current_glyph_func
        self.get_current_seal_id = get_current_seal_id_func
        
        self.on_success = on_success_func
        self.on_error = on_error_func
        self.on_progress = on_progress_func
        self.on_pre_capture = on_pre_capture_func
        self.on_post_capture = on_post_capture_func
        
        self._capture_lock = threading.Lock()

    def format_datetime(self, text: str, now: time.struct_time) -> str:
        """Formatuje kody daty/czasu w tekście."""
        codes = ["yyyy", "yy", "MMMM", "MM", "dddd", "ddd", "dd", "d", "HH", "mm", "ss"]
        import re
        pattern = "|".join(map(re.escape, codes))
        parts = re.split(f"({pattern})", text)

        months = ["January", "February", "March", "April", "May", "June", 
                  "July", "August", "September", "October", "November", "December"]
        months_pl = ["stycznia", "lutego", "marca", "kwietnia", "maja", "czerwca",
                     "lipca", "sierpnia", "września", "października", "listopada", "grudnia"]

        lang = self.config.get("language", "pl")
        month_list = months_pl if lang == "pl" else months

        result = ""
        for i, part in enumerate(parts):
            if i % 2 == 1:
                if part == "yyyy":
                    result += time.strftime("%Y", now)
                elif part == "yy":
                    result += time.strftime("%y", now)
                elif part == "MMMM":
                    result += month_list[now.tm_mon - 1]
                elif part == "MM":
                    result += f"{now.tm_mon:02d}"
                elif part == "dd":
                    result += f"{now.tm_mday:02d}"
                elif part == "d":
                    result += str(now.tm_mday)
                elif part == "HH":
                    result += f"{now.tm_hour:02d}"
                elif part == "mm":
                    result += f"{now.tm_min:02d}"
                elif part == "ss":
                    result += f"{now.tm_sec:02d}"
                else:
                    result += part
            else:
                result += part
        return result

    def render_filename_prefix(self) -> str:
        """Generuje dynamiczny prefiks pliku z szablonu w ustawieniach."""
        if not self.config.get("use_capture_filename_prefix", True):
            return ""
        template = self.config.get("capture_filename_prefix", "timechain_capture_%blockheight%_")
        data = self.get_data_snapshot()
        now = time.localtime()
        
        # Swatch Internet Time
        t_now = time.gmtime()
        utc_sec = (t_now.tm_hour * 3600) + (t_now.tm_min * 60) + t_now.tm_sec
        cet_sec = (utc_sec + 3600) % 86400
        beats_val = f"@{int(cet_sec / 86.4):03d}"

        # Hash
        blockhash = data.get("hash_full", "00000000000000000000000000000000")
        hash_val = blockhash
        if not self.config.get("display_full_hash", False):
            hash_val = blockhash[:8] + "..." + blockhash[-8:] if len(blockhash) > 16 else blockhash

        replacements = {
            '@': beats_val,
            '%blockheight%': str(data.get("blockheight", 0)),
            '%hash%': hash_val,
            '%glyph%': self.get_current_glyph(),
            '%seal%': self.get_current_seal_id(),
            '%veritas%': "Veritas L3"
        }

        import re
        parts = re.split(r"(%glyph%|%blockheight%|%hash%|%veritas%|%seal%|@|'[^']*')", template)
        rendered = ""
        for j, part in enumerate(parts):
            if not part:
                continue
            if j % 2 == 1:
                if part.startswith("'") and part.endswith("'"):
                    rendered += part[1:-1]
                elif part in replacements:
                    rendered += replacements[part]
                else:
                    rendered += part
            else:
                rendered += self.format_datetime(part, now)
        return rendered

    def _get_capture_filename(self, extension: str) -> str:
        capture_dir = self.config.get("capture_folder", os.path.join(os.path.expanduser("~"), "Timechain_Captures"))
        os.makedirs(capture_dir, exist_ok=True)
        prefix = self.render_filename_prefix()
        now = datetime.datetime.now()
        return os.path.join(capture_dir, f"{prefix}{now.strftime('%Y%m%d_%H%M%S_%f')[:-3]}.{extension}")

    def _get_capture_bbox(self, region_bbox: Optional[Tuple[int, int, int, int]] = None) -> Optional[Dict[str, int]]:
        if region_bbox:
            return {'left': region_bbox[0], 'top': region_bbox[1], 'width': region_bbox[2], 'height': region_bbox[3]}
            
        choice = self.config.get("capture_screen", "Wszystkie ekrany")
        
        # If mss is available, we try to use it based on config choice
        if _OPTIONAL_DEPENDENCIES['mss']:
            try:
                if choice == "Wszystkie ekrany":
                    with mss.mss() as sct:
                        return sct.monitors[0]
                        
                # Monitor {width}x{height} @ ({x},{y})
                match = re.search(r'Monitor (\d+)x(\d+) @ \((\-?\d+),(\-?\d+)\)', choice)
                if match:
                    w, h, x, y = map(int, match.groups())
                    return {'left': x, 'top': y, 'width': w, 'height': h}
            except Exception as e:
                logging.debug(f"Nie udało się sparsować wybranego monitora z ustawień, próbuję kolejnej metody: {e}")
                
        # Fallback to screeninfo
        if _OPTIONAL_DEPENDENCIES['screeninfo']:
            from screeninfo import get_monitors
            try:
                for m in get_monitors():
                    return {'left': m.x, 'top': m.y, 'width': m.width, 'height': m.height}
            except Exception as e:
                logging.debug(f"screeninfo.get_monitors() nie powiodło się, próbuję kolejnej metody: {e}")
                
        # Fallback to PyQt5 screen geometry
        try:
            from PyQt5.QtWidgets import QApplication
            app = QApplication.instance()
            if app:
                screen = app.primaryScreen()
                rect = screen.geometry()
                dpr = screen.devicePixelRatioF() if screen else 1.0
                return {
                    'left': int(rect.x() * dpr),
                    'top': int(rect.y() * dpr),
                    'width': int(rect.width() * dpr),
                    'height': int(rect.height() * dpr)
                }
        except Exception as e:
            logging.debug(f"Nie udało się pobrać geometrii ekranu Qt, wracam do wartości domyślnych: {e}")
            
        return None

    def _submit_capture_task(self, task_func: Callable, *args, skip_hide: bool = False) -> None:
        if not self._capture_lock.acquire(blocking=False):
            self.on_error("Inny proces przechwytywania jest już w toku.")
            return
            
        def task_wrapper():
            should_hide = not skip_hide and self.config.get("hide_widget_on_capture", True) and (not args or not args[0])
            try:
                if should_hide and self.on_pre_capture:
                    self.on_pre_capture()
                    time.sleep(0.3) # Poczekaj na ukrycie okna
                task_func(*args)
            finally:
                if should_hide and self.on_post_capture:
                    self.on_post_capture()
                self._capture_lock.release()
                
        threading.Thread(target=task_wrapper, daemon=True).start()

    def capture_screenshot(self, region_bbox: Optional[Tuple[int, int, int, int]] = None) -> None:
        pre_grabbed_img = None
        skip_hide = False
        
        if not _OPTIONAL_DEPENDENCIES.get('mss', False):
            try:
                from PyQt5.QtWidgets import QApplication
                from PyQt5.QtCore import QBuffer, QIODevice
                import io
                
                app = QApplication.instance()
                if app and threading.current_thread() == threading.main_thread():
                    bbox = self._get_capture_bbox(region_bbox)
                    if bbox:
                        should_hide = self.config.get("hide_widget_on_capture", True)
                        if should_hide and self.on_pre_capture:
                            self.on_pre_capture()
                            app.processEvents()
                            time.sleep(0.3)
                            app.processEvents()
                        
                        screen = _get_screen_for_physical_point(bbox['left'], bbox['top']) or app.primaryScreen()
                        dpr = screen.devicePixelRatioF() if screen else 1.0
                        pixmap = screen.grabWindow(0, int(bbox['left'] / dpr), int(bbox['top'] / dpr), int(bbox['width'] / dpr), int(bbox['height'] / dpr))
                        
                        if should_hide and self.on_post_capture:
                            self.on_post_capture()
                            app.processEvents()
                            
                        buffer = QBuffer()
                        buffer.open(QIODevice.ReadWrite)
                        pixmap.save(buffer, "PNG")
                        pre_grabbed_img = Image.open(io.BytesIO(buffer.data())).convert("RGB")
                        skip_hide = True
            except Exception as e:
                logging.warning(f"Thread-safe PyQt5 pre-grab failed: {e}")
                
        self._submit_capture_task(self._screenshot_worker, region_bbox, pre_grabbed_img, skip_hide=skip_hide)
        
    def capture_video(self, region_bbox: Optional[Tuple[int, int, int, int]] = None) -> None:
        if not all(_OPTIONAL_DEPENDENCIES[k] for k in ['cv2', 'numpy', 'mss']):
            self.on_error("Brakujące zależności. Nagrywanie wideo wymaga requests, mss, opencv-python i numpy.")
            return
        self._submit_capture_task(self._video_worker, region_bbox)
        
    def capture_gif(self, region_bbox: Optional[Tuple[int, int, int, int]] = None) -> None:
        if not _OPTIONAL_DEPENDENCIES['mss']:
            self.on_error("Brakujące zależności. Nagrywanie GIF wymaga mss.")
            return
        self._submit_capture_task(self._gif_worker, region_bbox)

    def _screenshot_worker(self, region_bbox: Optional[Tuple[int, int, int, int]] = None, pre_grabbed_img: Optional[Image.Image] = None) -> None:
        try:
            file_path = self._get_capture_filename("png")
            bbox = self._get_capture_bbox(region_bbox)
            if not bbox:
                self.on_error("Nie udało się pobrać geometrii ekranu.")
                return
            
            if pre_grabbed_img is not None:
                img = pre_grabbed_img
            else:
                from PIL import ImageGrab
                if _OPTIONAL_DEPENDENCIES['mss']:
                    with mss.mss() as sct:
                        sct_img = sct.grab(bbox)
                        img = Image.frombytes("RGB", sct_img.size, sct_img.bgra, "raw", "BGRX")
                else:
                    # FIX: poprzednio próbowaliśmy tutaj screen.grabWindow() — metody Qt
                    # GUI (QScreen.grabWindow) muszą być wołane WYŁĄCZNIE z wątku
                    # głównego, a _screenshot_worker() działa na wątku roboczym
                    # (_submit_capture_task). To niezdefiniowane zachowanie/ryzyko
                    # crasha, nie "gorszy, ale bezpieczny" fallback. Bezpieczny grab na
                    # głównym wątku już się odbył wcześniej w capture_screenshot() (i
                    # trafia tu jako pre_grabbed_img); jeśli GO zabrakło, idziemy od razu
                    # do PIL.ImageGrab, które jest bezpieczne z dowolnego wątku, zamiast
                    # ponawiać wywołanie Qt z niewłaściwego wątku.
                    logging.warning("mss niedostępne i brak pre_grabbed_img — używam PIL.ImageGrab (bezpieczne wątkowo) zamiast Qt grabWindow z wątku roboczego.")
                    img = ImageGrab.grab(bbox=(bbox['left'], bbox['top'], bbox['left'] + bbox['width'], bbox['top'] + bbox['height']))

            data = self.get_data_snapshot()
            watermarked = PillowWatermarkEngine.add_watermark(
                img, self.config, self.get_watermark_text(),
                self.get_current_glyph(), data.get("blockheight", 0),
                data.get("hash_full", ""), self.get_current_seal_id()
            )
            self._save_png_with_veritas_metadata(file_path, watermarked, data)
            
            self._post_stamp_actions(file_path)
            self.on_success(file_path, "Zrzut ekranu")
        except Exception as e:
            logging.error(f"Błąd zrzutu ekranu: {e}")
            self.on_error(str(e))

    def _video_worker(self, region_bbox: Optional[Tuple[int, int, int, int]] = None) -> None:
        out = None
        try:
            file_path = self._get_capture_filename("mp4")
            bbox = self._get_capture_bbox(region_bbox)
            if not bbox:
                self.on_error("Brak geometrii monitora.")
                return

            FPS, FRAME_TIME = 20.0, 1.0 / 20.0
            # FIX: większość koderów MP4 (H.264/mp4v) wymaga parzystej szerokości i
            # wysokości klatki. Zaokrąglenie TYLKO parametru VideoWriter nie
            # wystarczyłoby — musi być spójne z tym, co faktycznie przechwytujemy i
            # zapisujemy każdą klatkę, więc korygujemy bbox raz, na samym początku.
            bbox['width'] = bbox['width'] & ~1
            bbox['height'] = bbox['height'] & ~1
            out = cv2.VideoWriter(file_path, cv2.VideoWriter_fourcc(*'mp4v'), FPS, (bbox['width'], bbox['height']))
            
            data = self.get_data_snapshot()
            w_text = self.get_watermark_text()
            glyph = self.get_current_glyph()
            seal_id = self.get_current_seal_id()
            
            with mss.mss() as sct:
                end_time = time.time() + self.config.get("video_duration", 10)
                while time.time() < end_time:
                    start_time = time.perf_counter()
                    sct_img = sct.grab(bbox)
                    img = Image.frombytes("RGB", sct_img.size, sct_img.bgra, "raw", "BGRX")
                    
                    watermarked_frame = PillowWatermarkEngine.add_watermark(
                        img, self.config, w_text, glyph,
                        data.get("blockheight", 0), data.get("hash_full", ""), seal_id
                    )
                    out.write(cv2.cvtColor(np.array(watermarked_frame), cv2.COLOR_RGB2BGR))
                    
                    sleep_time = FRAME_TIME - (time.perf_counter() - start_time)
                    if sleep_time > 0:
                        time.sleep(sleep_time)
            
            # P0.1: Finalize MP4 container (flush + write moov atom) BEFORE hashing / OTS / RFC3161 / OP_RETURN
            if out is not None:
                out.release()
                out = None

            self._post_stamp_actions(file_path)
            self.on_success(file_path, "Wideo")
        except Exception as e:
            logging.error(f"Błąd wideo: {e}")
            self.on_error(str(e))
        finally:
            if out is not None:
                out.release()

    def _gif_worker(self, region_bbox: Optional[Tuple[int, int, int, int]] = None) -> None:
        try:
            file_path = self._get_capture_filename("gif")
            bbox = self._get_capture_bbox(region_bbox)
            frames = []
            if not bbox:
                self.on_error("Brak geometrii monitora.")
                return

            data = self.get_data_snapshot()
            w_text = self.get_watermark_text()
            glyph = self.get_current_glyph()
            seal_id = self.get_current_seal_id()
            
            with mss.mss() as sct:
                end_time = time.time() + self.config.get("gif_duration", 7)
                while time.time() < end_time:
                    sct_img = sct.grab(bbox)
                    img = Image.frombytes("RGB", sct_img.size, sct_img.bgra, "raw", "BGRX")
                    
                    watermarked_frame = PillowWatermarkEngine.add_watermark(
                        img, self.config, w_text, glyph,
                        data.get("blockheight", 0), data.get("hash_full", ""), seal_id
                    )
                    frames.append(watermarked_frame.convert('P', palette=Image.Palette.ADAPTIVE))
                    time.sleep(0.1)
            
            if frames:
                frames[0].save(file_path, save_all=True, append_images=frames[1:], duration=100, loop=0)
                self._post_stamp_actions(file_path)
                self.on_success(file_path, "Animacja GIF")
        except Exception as e:
            logging.error(f"Błąd GIF: {e}")
            self.on_error(str(e))
        finally:
            frames.clear()

    def _post_stamp_actions(self, stamped_path: str):
        """Wykonuje akcje po stemplowaniu (OTS, RFC 3161, OP_RETURN)."""
        if self.config.get("ots_enabled", False):
            tse.submit_to_ots(stamped_path, self.config.get("ots_calendar_url"), config=self.config)
            
        if self.config.get("rfc3161_enabled", False):
            tse.submit_to_rfc3161(stamped_path, self.config.get("rfc3161_server_url"), config=self.config)
            
        if self.config.get("opreturn_enabled", False):
            # Tworzenie transakcji OP_RETURN
            data = self.get_data_snapshot()
            prefix = self.config.get("opreturn_payload_prefix", "VERITAS:")
            max_bytes = min(80, int(self.config.get("opreturn_max_bytes", 80)))
            
            seal_id = self.get_current_seal_id()
            glyph = self.get_current_glyph()
            file_hash = tse.compute_file_sha256(stamped_path)

            # --- Payload assembly: kanoniczny budowniczy (single source of truth) ---
            # AUDYT 2026-06: ta logika (Z2 hardening: dynamiczny fallback prefiksu,
            # min. 80-bitowy floor na commitment, bezpieczne ucinanie UTF-8) żyła
            # wcześniej TYLKO tutaj, zduplikowana niezależnie (i mniej bezpiecznie)
            # w qt_dialogs.py i timechain_app.py. Przeniesiona do
            # veritas_engine.build_veritas_anchor_payload() jako jedyne źródło prawdy.
            if ve is None:
                logging.error("[OP_RETURN] Moduł veritas_engine niedostępny — anchoring wstrzymany.")
                return

            anchor = ve.build_veritas_anchor_payload(
                prefix=prefix,
                seal_id=seal_id,
                commitment_hex=file_hash,
                glyph=glyph,
                max_bytes=max_bytes,
            )
            if not anchor["ok"]:
                logging.error(f"[OP_RETURN] Anchoring pliku {stamped_path!r} wstrzymany: {anchor['error']}")
                return

            payload = anchor["payload"]
            hash_commitment_bits = anchor["commitment_bits"]
            prefix = anchor["prefix_used"]  # może być fallbackiem "V:" — odzwierciedlamy w raporcie poniżej

            # Generowanie PSBT i zapisywanie plików do podkatalogu PSBT/
            tx_res = tse.generate_opreturn_psbt(
                payload, 
                self.config.get("opreturn_fee_sat_per_vb", 3), 
                max_bytes,
                node_url=self.config.get("bitcoin_core_rpc_url", "") if self.config.get("opreturn_use_bitcoin_core", False) else None,
                node_user=self.config.get("bitcoin_core_rpc_user", ""),
                node_pass=self.config.get("bitcoin_core_rpc_pass", ""),
                config=self.config
            )
            
            capture_folder = self.config.get("capture_folder", os.path.join(os.path.expanduser("~"), "Timechain_Captures"))
            psbt_dir = os.path.join(capture_folder, "PSBT")
            os.makedirs(psbt_dir, exist_ok=True)
            
            import re
            basename = os.path.basename(stamped_path)
            stem = os.path.splitext(basename)[0]
            stem = re.sub(r'[^a-zA-Z0-9_\-\.]', '_', stem)
            if not stem or stem.startswith('.'):
                stem = "stamped_data"
            
            psbt_bin_path = os.path.join(psbt_dir, stem + ".psbt")
            psbt_b64_path = os.path.join(psbt_dir, stem + ".psbt.b64")
            txt_path = os.path.join(psbt_dir, stem + ".txt")
            
            # Zapisz BIN PSBT
            psbt_b64 = tx_res.get("psbt_b64", "")
            if not psbt_b64:
                logging.error(
                    f"[OP_RETURN] generate_opreturn_psbt nie zwróciło danych dla {stamped_path!r} — "
                    "pomijam zapis plików PSBT, żeby nie tworzyć zerobajtowych/mylących artefaktów."
                )
                return
                
            with open(psbt_bin_path, 'wb') as f:
                f.write(base64.b64decode(psbt_b64))
            # Zapisz B64
            with open(psbt_b64_path, 'w', encoding='ascii') as f:
                f.write(psbt_b64)
                
            # Zapisz plik raportu tekstowego
            now = datetime.datetime.now()
            is_funded = tx_res.get("funded", False)
            with open(txt_path, 'w', encoding='utf-8') as f:
                # FIX: ten nagłówek był zapisywany BEZWARUNKOWO jako "UNFUNDED PSBT
                # TEMPLATE", nawet gdy tx_res["funded"] było True (transakcja realnie
                # sfinansowana przez węzeł Bitcoin (JSON-RPC), z prawdziwym, wybranym
                # UTXO) — myląca, nieprawdziwa etykieta w tym przypadku.
                if is_funded:
                    f.write(f"# FUNDED PSBT — automatycznie sfinansowana przez węzeł Bitcoin (JSON-RPC).\n")
                    f.write(f"# Import {os.path.basename(psbt_bin_path)} do Sparrow/Electrum i zweryfikuj przed podpisaniem.\n")
                else:
                    f.write(f"# UNFUNDED PSBT TEMPLATE — requires coin selection before broadcast.\n")
                    f.write(f"# Import {os.path.basename(psbt_bin_path)} into Sparrow or Electrum.\n")
                    f.write(f"#\n")
                    if not self.config.get("offline_utxo_txid"):
                        f.write(f"# Ten szablon używa PLACEHOLDERA zamiast realnego UTXO (input:\n")
                        f.write(f"# txid=000...0, vout=0xffffffff) — portfele go ODRZUCĄ bez ręcznej\n")
                        f.write(f"# podmiany wejścia. Aby generować od razu gotowe do podpisu PSBT:\n")
                        f.write(f"#   - skonfiguruj własny węzeł Bitcoin (JSON-RPC, auto-finansowanie), lub\n")
                        f.write(f"#   - ustaw offline_utxo_txid / offline_utxo_vout w configu na realny UTXO.\n")
                        f.write(f"#\n")
                f.write(f"#\n")
                f.write(f"# IMPORTANT SAFETY WARNING:\n")
                f.write(f"# This transaction contains 1 input (UTXO) and 1 output (OP_RETURN, value 0).\n")
                f.write(f"# Since there is no change output, wallets like Sparrow/Electrum may default to\n")
                f.write(f"# allocating the ENTIRE input UTXO amount as a fee to miners (Excessive Fee risk).\n")
                f.write(f"# Always verify the change output and fee rate manually before signing!\n")
                f.write(f"#\n")
                f.write(f"source_file:          {stamped_path}\n")
                f.write(f"seal_id:              {seal_id}\n")
                f.write(f"glyph:                {glyph}\n")
                f.write(f"file_sha256:          {file_hash}\n")
                f.write(f"hash_commitment_bits: {hash_commitment_bits}\n")
                f.write(f"payload:              {payload}\n")
                f.write(f"payload_bytes:        {len(payload.encode('utf-8'))}\n")
                f.write(f"fee_est_sat:          {tx_res.get('fee_sat', 0)}\n")
                f.write(f"txid_template:        {tx_res.get('txid_expected', '')}\n")
                f.write(f"block_height:         {data.get('blockheight', '')}\n")
                f.write(f"block_hash:           {data.get('hash_full', '')}\n")
                f.write(f"psbt_binary:          {psbt_bin_path}\n")
                f.write(f"psbt_b64:             {psbt_b64_path}\n")
                if not self.config.get("ots_enabled"):
                    f.write(f"#\n")
                    f.write(f"# WARNING: OpenTimestamps (OTS) was DISABLED during this capture.\n")
                    f.write(f"# The on-chain OP_RETURN payload above is an identifier/discovery tag\n")
                    f.write(f"# only ({hash_commitment_bits}-bit hash prefix), NOT a self-contained\n")
                    f.write(f"# cryptographic proof of this exact file's integrity without this\n")
                    f.write(f"# local manifest and the matching .psbt being preserved unaltered.\n")
                
            logging.info(f"OP_RETURN Anchor stworzony: {psbt_bin_path}")

    def _save_png_with_veritas_metadata(
        self,
        file_path: str,
        image: Image.Image,
        data: Dict,
        orig_hash: Optional[str] = None,
        source_file_hash: Optional[str] = None,
    ):
        """Zapisuje obraz PNG wraz z metadanymi i sygnaturą kryptograficzną Veritas.

        `veritas_orig_hash` i podpis `veritas_signature` wiążą kanoniczne bajty
        zapisywanego obrazu PNG (bez metadanych tEXt), aby `_verify_png_file`
        weryfikował faktyczną integralność ostemplowanego obrazu bez fałszywych
        alarmów. Hash pliku źródłowego (przed stemplowaniem) jest zapisywany
        osobno jako `veritas_source_hash`.
        """
        import io
        import hashlib
        from PIL.PngImagePlugin import PngInfo

        meta = PngInfo()
        seal_id = self.get_current_seal_id()
        blockheight = data.get("blockheight", 0)
        blockhash = data.get("hash_full", "")
        glyph = self.get_current_glyph()

        meta.add_text("veritas_seal", str(seal_id))
        meta.add_text("veritas_blockheight", str(blockheight))
        meta.add_text("veritas_blockhash", str(blockhash))
        meta.add_text("veritas_glyph", str(glyph))
        if source_file_hash:
            meta.add_text("veritas_source_hash", str(source_file_hash))

        glyph_type = self.config.get("glyph_type", "text")
        if glyph_type == "crypto":
            pubkey = self.config.get("glyph_public_key", "")
            priv_key_str = self.config.get("glyph_private_key", "")
            if pubkey:
                meta.add_text("veritas_public_key", str(pubkey))
            if priv_key_str and ve:
                privkey = ve.derive_privkey_from_seed(priv_key_str)
                if privkey:
                    # Liczymy kanoniczny hash ostemplowanego obrazu PNG bez chunków tEXt
                    if not orig_hash:
                        buffer = io.BytesIO()
                        image.save(buffer, "PNG")
                        orig_hash = hashlib.sha256(buffer.getvalue()).hexdigest()

                    sig_bytes = ve.create_proof_signature(privkey, bytes.fromhex(orig_hash))
                    sig_hex = sig_bytes.hex()

                    meta.add_text("veritas_orig_hash", str(orig_hash))
                    meta.add_text("veritas_signature", str(sig_hex))

        image.save(file_path, "PNG", pnginfo=meta)

    def stamp_file(self, dropped_path: str):
        """Rozpoczyna asynchroniczny routing stemplowania pojedynczego pliku/katalogu."""
        self._submit_capture_task(self._stamp_file_routing, dropped_path)

    def _stamp_file_routing(self, dropped_path: str):
        try:
            path = dropped_path.strip('{}\'"')
            path = os.path.normpath(path)

            if not os.path.exists(path):
                self.on_error(f"Nieprawidłowy plik lub katalog: {path}")
                return

            if os.path.isdir(path):
                images = []
                pdfs = []
                valid_img_exts = ['.png', '.jpg', '.jpeg', '.gif', '.webp', '.bmp']
                for root, _, files in os.walk(path):
                    for f in files:
                        ext = os.path.splitext(f)[1].lower()
                        full_path = os.path.join(root, f)
                        if ext in valid_img_exts: 
                            images.append(full_path)
                        elif ext == '.pdf': 
                            pdfs.append(full_path)
                if not images and not pdfs:
                    self.on_error("Brak wspieranych plików w folderze.")
                    return
                # Do masowego stemplowania wywołujemy callback powiadamiający
                self.on_progress(0, len(images) + len(pdfs), f"Znaleziono {len(images)} obrazów i {len(pdfs)} PDF-ów do ostemplowania.")
                self._stamp_batch_mixed(pdfs, images)
                return

            ext = os.path.splitext(path)[1].lower()
            if ext in ['.png', '.jpg', '.jpeg', '.gif', '.webp', '.bmp']:
                self._stamp_image(path)
            elif ext == '.pdf':
                self._stamp_pdf(path, "bottom-center")
            else:
                self.on_error(f"Nieobsługiwany format pliku: {ext}")
        except Exception as e:
            logging.error(f"Błąd stemplowania: {e}")
            self.on_error(str(e))

    def _stamp_image(self, original_path: str) -> None:
        try:
            with Image.open(original_path) as verify_img:
                verify_img.verify()

            # P1.1: Zawsze zapisuj ostemplowany obraz jako .png (nigdy bajty PNG pod .jpg/.webp/.bmp)
            new_filename = self._get_capture_filename("png")
            source_hash = tse.compute_file_sha256(original_path)

            with Image.open(original_path) as img:
                data = self.get_data_snapshot()
                watermarked = PillowWatermarkEngine.add_watermark(
                    img, self.config, self.get_watermark_text(),
                    self.get_current_glyph(), data.get("blockheight", 0),
                    data.get("hash_full", ""), self.get_current_seal_id()
                )
            # Zapisz hash źródłowy osobno jako veritas_source_hash; veritas_orig_hash i podpis
            # wiążą faktyczne bajty ostemplowanego PNG, eliminując fałszywy alarm ZMODYFIKOWANY.
            self._save_png_with_veritas_metadata(
                new_filename,
                watermarked,
                data,
                orig_hash=None,
                source_file_hash=source_hash,
            )

            self._post_stamp_actions(new_filename)
            self.on_success(new_filename, "Obraz")
        except Exception as e:
            logging.error(f"Błąd stemplowania obrazu: {e}")
            self.on_error(f"Nie udało się ostemplować obrazu: {e}")

    def _stamp_pdf(self, pdf_path: str, preset: str = "bottom-center", batch_mode: bool = False):
        try:
            import pikepdf
            from reportlab.pdfgen import canvas
            from reportlab.lib import colors
            import io

            data = self.get_data_snapshot()
            seal_lines = self.get_watermark_text().replace('₿', 'B').split('\n')
            seal_id = self.get_current_seal_id()

            f_size = self.config.get("pdf_font_size", 10)
            f_color_hex = self.config.get("pdf_font_color", "#F2A900")
            line_height = f_size * 1.3

            with pikepdf.Pdf.open(pdf_path) as pdf:
                total_pages = len(pdf.pages)
                overlay_cache = {}
                
                for i, page in enumerate(pdf.pages):
                    if not batch_mode:
                        self.on_progress(i + 1, total_pages, f"Przetwarzanie PDF: {i + 1}/{total_pages} stron")
                        
                    mb = page.mediabox
                    w, h = float(mb[2]) - float(mb[0]), float(mb[3]) - float(mb[1])
                    size_key = (round(w, 2), round(h, 2))

                    if size_key not in overlay_cache:
                        packet = io.BytesIO()
                        can = canvas.Canvas(packet, pagesize=(w, h))
                        
                        pdf_font_name = _get_pdf_unicode_font(bold=True)
                        # Jeśli nie udało się znaleźć żadnej czcionki TTF (fallback na
                        # wbudowaną Helvetica-Bold), sanityzujemy tekst do Latin-1,
                        # żeby drawString() nie rzucił UnicodeEncodeError.
                        safe_seal_lines = seal_lines
                        if pdf_font_name in ("Helvetica-Bold", "Helvetica"):
                            safe_seal_lines = [
                                line.encode("latin-1", errors="replace").decode("latin-1")
                                for line in seal_lines
                            ]

                        can.saveState()
                        if preset != "ghost-mode":
                            can.setFont(pdf_font_name, f_size)
                            can.setFillColor(colors.HexColor(f_color_hex))
                            can.setStrokeColor(colors.transparent)
                        else:
                            can.setFont(pdf_font_name, f_size)
                            can.setFillColor(colors.Color(0,0,0, alpha=0.01))
                            can.setStrokeColor(colors.transparent)
                            
                        # Ustalanie współrzędnych zaczepienia w PDF
                        if preset in ["bottom-center", "ghost-mode"]:
                            y_start = (len(seal_lines) + 1) * line_height + 15
                            x_align = w / 2
                            anchor = "center"
                        elif preset == "top-left":
                            y_start = h - line_height - 5
                            x_align = 20
                            anchor = "left"
                        elif preset == "top-right":
                            y_start = h - line_height - 5
                            x_align = w - 20
                            anchor = "right"
                        elif preset == "bottom-left":
                            y_start = (len(seal_lines) + 1) * line_height + 15
                            x_align = 20
                            anchor = "left"
                        elif preset == "bottom-right":
                            y_start = (len(seal_lines) + 1) * line_height + 15
                            x_align = w - 20
                            anchor = "right"
                        else:
                            y_start = (len(seal_lines) + 1) * line_height + 15
                            x_align = w / 2
                            anchor = "center"
                            
                        y_pos = y_start
                        for line in safe_seal_lines:
                            if line.strip():
                                if anchor == "center": 
                                    can.drawCentredString(x_align, y_pos, line.strip())
                                elif anchor == "left": 
                                    can.drawString(x_align, y_pos, line.strip())
                                else: 
                                    can.drawRightString(x_align, y_pos, line.strip())
                                y_pos -= line_height
                        
                        pdf_font_reg = _get_pdf_unicode_font(bold=False)
                        safe_seal_id_text = f"Veritas Seal ID: {seal_id}"
                        if pdf_font_reg in ("Helvetica-Bold", "Helvetica"):
                            safe_seal_id_text = safe_seal_id_text.encode("latin-1", errors="replace").decode("latin-1")
                        can.setFont(pdf_font_reg, max(6, f_size - 2))
                        if anchor == "center": 
                            can.drawCentredString(x_align, y_pos - (f_size * 0.2), safe_seal_id_text)
                        elif anchor == "left": 
                            can.drawString(x_align, y_pos - (f_size * 0.2), safe_seal_id_text)
                        else: 
                            can.drawRightString(x_align, y_pos - (f_size * 0.2), safe_seal_id_text)
                        can.restoreState()
                        
                        can.save()
                        packet.seek(0)
                        overlay_cache[size_key] = pikepdf.Pdf.open(packet)
                    
                    # Nakładanie stempla
                    stamp_pdf = overlay_cache[size_key]
                    page.add_overlay(stamp_pdf.pages[0], shrink=False)

                # Metadata Update - ISO 32000-1 §14.3.2 XMP stream with XML escaping & cryptographic extension
                from xml.sax.saxutils import escape as xml_escape

                orig_hash = tse.compute_file_sha256(pdf_path)
                pubkey_tag = ""
                sig_tag = ""
                orig_hash_tag = f"<veritas:file_sha256>{xml_escape(str(orig_hash))}</veritas:file_sha256>"
                
                glyph_type = self.config.get("glyph_type", "text")
                if glyph_type == "crypto":
                    pubkey = self.config.get("glyph_public_key", "")
                    priv_key_str = self.config.get("glyph_private_key", "")
                    if pubkey:
                        pubkey_tag = f"<veritas:public_key>{xml_escape(str(pubkey))}</veritas:public_key>"
                    if priv_key_str and ve:
                        privkey = ve.derive_privkey_from_seed(priv_key_str)
                        if privkey:
                            sig_bytes = ve.create_proof_signature(privkey, bytes.fromhex(orig_hash))
                            sig_hex = sig_bytes.hex()
                            sig_tag = f"<veritas:signature>{xml_escape(str(sig_hex))}</veritas:signature>"
                
                xmp_data = (
                    f'<?xpacket begin="" id="W5M0MpCehiHzreSzNTczkc9d"?>'
                    f'<x:xmpmeta xmlns:x="adobe:ns:meta/">'
                    f'<rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#">'
                    f'<rdf:Description rdf:about="" xmlns:veritas="https://veritas-protocol.network">'
                    f'<veritas:seal>{xml_escape(str(seal_id))}</veritas:seal>'
                    f'<veritas:blockheight>{xml_escape(str(data.get("blockheight", "unknown")))}</veritas:blockheight>'
                    f'<veritas:hash>{xml_escape(str(data.get("hash_full", "unknown")))}</veritas:hash>'
                    f'<veritas:glyph>{xml_escape(str(self.get_current_glyph()))}</veritas:glyph>'
                    f'{orig_hash_tag}'
                    f'{pubkey_tag}'
                    f'{sig_tag}'
                    f'</rdf:Description></rdf:RDF></x:xmpmeta>'
                    f'<?xpacket end="w"?>'
                ).encode('utf-8')
                metadata_stream = pikepdf.Stream(pdf, xmp_data)
                metadata_stream[pikepdf.Name("/Type")] = pikepdf.Name("/Metadata")
                metadata_stream[pikepdf.Name("/Subtype")] = pikepdf.Name("/XML")
                pdf.Root.Metadata = metadata_stream

                # Zapisz nowy plik PDF (utwórz katalog + unikalny sufiks czasu przeciw cichym nadpisaniom)
                capture_folder = self.config.get("capture_folder", os.path.join(os.path.expanduser("~"), "Timechain_Captures"))
                os.makedirs(capture_folder, exist_ok=True)
                base_stem, base_ext = os.path.splitext(os.path.basename(pdf_path))
                ts_suffix = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%d_%H%M%S_%f")
                new_pdf_path = os.path.join(
                    capture_folder,
                    f"stamped_{base_stem}_{ts_suffix}{base_ext or '.pdf'}",
                )
                pdf.save(new_pdf_path)
                
                self._post_stamp_actions(new_pdf_path)
                if not batch_mode:
                    self.on_success(new_pdf_path, "PDF")
                return new_pdf_path

        except Exception as e:
            logging.error(f"Błąd stemplowania PDF: {e}")
            if not batch_mode:
                self.on_error(f"Błąd stemplowania PDF: {e}")
            return None

    def _stamp_batch_mixed(self, pdfs: List[str], images: List[str], preset: str = "bottom-center"):
        total = len(pdfs) + len(images)
        if total == 0:
            return
            
        completed = 0
        progress_lock = threading.Lock()
        
        def stamp_img_worker(img_path):
            nonlocal completed
            try:
                self._stamp_image(img_path)
            finally:
                with progress_lock:
                    completed += 1
                    self.on_progress(completed, total, f"Zapieczętowane: {completed}/{total} plików")

        def stamp_pdf_worker(pdf_path):
            nonlocal completed
            try:
                self._stamp_pdf(pdf_path, preset, batch_mode=True)
            finally:
                with progress_lock:
                    completed += 1
                    self.on_progress(completed, total, f"Zapieczętowane: {completed}/{total} plików")

        import concurrent.futures
        with concurrent.futures.ThreadPoolExecutor(max_workers=4) as executor:
            futures = []
            for img in images:
                futures.append(executor.submit(stamp_img_worker, img))
            for pdf in pdfs:
                futures.append(executor.submit(stamp_pdf_worker, pdf))
            concurrent.futures.wait(futures)
            
        self.on_success(f"folder (łącznie {total} plików)", "Masowe stemplowanie")
