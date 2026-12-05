#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Veritas Timechain Widget — Dependency Diagnostics & Auto-Installer Advisor
========================================================================
Diagnostyka systemu i zależności bibliotek python/systemowych dla Linux Mint i innych OS.
"""

import os
import sys
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
import platform
import subprocess
import shutil
from dependency_probe import probe_import

# Kolory w terminalu
class Colors:
    HEADER = '\033[95m'
    BLUE = '\033[94m'
    CYAN = '\033[96m'
    GREEN = '\033[92m'
    WARNING = '\033[93m'
    FAIL = '\033[91m'
    ENDC = '\033[0m'
    BOLD = '\033[1m'
    UNDERLINE = '\033[4m'

def print_header(title):
    print(f"\n{Colors.HEADER}{Colors.BOLD}{'=' * 60}")
    print(f" {title}")
    print(f"{'=' * 60}{Colors.ENDC}")

# Definicje zależności
DEPENDENCIES = {
    # "nazwa_pip": ("nazwa_importu", status_wymagany, "funkcjonalnosc_w_aplikacji")
    "veritas-lite": ("veritas_lite", True, "Rdzeń protokołu Warstwy 1: M_E, CHECK-V1, Agent Flight Recorder, OTS/RFC3161 (Krytyczna)"),
    "Pillow": ("PIL", True, "Przetwarzanie obrazu i nakładanie znaków wodnych (Krytyczna)"),
    "PyQt5": ("PyQt5", True, "Główny nowoczesny interfejs użytkownika (Krytyczna dla wersji QT)"),
    "requests": ("requests", True, "Automatyczne pobieranie wysokości bloku, hasha i mempoola z sieci (Krytyczna)"),
    "mss": ("mss", False, "Szybkie i wydajne wykonywanie zrzutów ekranu"),
    "opencv-python": ("cv2", False, "Nagrywanie sekwencji wideo (MP4) z pulpitów"),
    "numpy": ("numpy", False, "Operacje macierzowe i przetwarzanie klatek wideo"),
    "pynput": ("pynput", False, "Globalne skróty klawiszowe działające w tle"),
    "pyperclip": ("pyperclip", False, "Kopiowanie wygenerowanych skrótów/adresów do schowka"),
    "simpleaudio": ("simpleaudio", False, "Dźwięki systemowe i akustyczne potwierdzenia stempla"),
    "soundcard": ("soundcard", False, "Przechwytywanie audio (loopback głośników/mikrofon) dla spektrometru audio-reactive"),
    "qrcode": ("qrcode", False, "Generowanie kodów QR dla znaku wodnego i okna About"),
    "screeninfo": ("screeninfo", False, "Wykrywanie geometrii wielu monitorów i rozdzielczości"),
    "pikepdf": ("pikepdf", False, "Zaawansowane stemplowanie i modyfikacja istniejących plików PDF"),
    "reportlab": ("reportlab", False, "Modyfikacje płótna PDF (Canvas) i dodawanie warstw stempla"),
    "opentimestamps": ("opentimestamps", False, "Niezaprzeczalne stemplowanie czasu L2 via OpenTimestamps"),
    "embit": ("embit", False, "Generowanie nowych fraz mnemonicznych BIP39 (okno klucza prywatnego OP_RETURN, wersja QT)"),
    "hwi": ("hwilib", False, "Obsługa fizycznych portfeli sprzętowych USB (Coldcard, Trezor, BitBox02, Ledger, Jade)"),
    "websocket-client": ("websocket", False, "P2P Gossip & Rozproszona komunikacja z relayami Nostr"),
    "z3-solver": ("z3", False, "Solver symboliczny Z3 dla zaawansowanej weryfikacji spójności aksjomatów Veritas (opcjonalne, cieżkie)"),
    "tkinterdnd2": ("tkinterdnd2", False, "Wsparcie przeciągania plików w wersji Tkinter (timechain_app.py)")
}

def get_linux_distro():
    """Wykrywa nazwę dystrybucji Linuksa."""
    if platform.system() != "Linux":
        return platform.system()
    
    try:
        if os.path.exists("/etc/os-release"):
            with open("/etc/os-release", "r") as f:
                lines = f.readlines()
            info = {}
            for line in lines:
                if "=" in line:
                    k, v = line.strip().split("=", 1)
                    info[k] = v.strip('"')
            return info.get("NAME", "Linux")
    except Exception:
        pass
    return "Linux"

def check_package(pip_name, import_name):
    """Prawdziwy import. find_spec nie wystarcza — uszkodzony wheel też ma spec."""
    return probe_import(import_name, pip_name)["ok"]

def check_system_dependency(cmd):
    """Sprawdza, czy dane narzędzie CLI jest dostępne."""
    return shutil.which(cmd) is not None

def run_cmd(args):
    """Uruchamia komendę i zwraca jej kod wyjścia."""
    try:
        res = subprocess.run(args, capture_output=False, check=True)
        return res.returncode == 0
    except Exception:
        return False

def _ask_install(prompt: str) -> bool:
    """Pytanie y/N. Brak terminala albo EOF nie jest błędem — instalacja stoi."""
    if sys.stdin is None or not sys.stdin.isatty():
        print("\nWejście nieinteraktywne — instalacja pominięta.")
        return False
    try:
        choice = input(prompt).strip().lower()
    except EOFError:
        print("\nEOF — instalacja pominięta.")
        return False
    return choice in ("y", "yes", "tak")


def main():
    print_header("DIAGNOSTYKA SYSTEMU VERITAS TIMECHAIN WIDGET")
    
    distro = get_linux_distro()
    is_linux = platform.system() == "Linux"
    is_debian_like = distro.lower() in ["linux mint", "ubuntu", "debian", "pop!_os", "elementary os"]
    
    print(f"System operacyjny:  {Colors.BOLD}{platform.system()} ({platform.release()}){Colors.ENDC}")
    print(f"Dystrybucja:        {Colors.BOLD}{distro}{Colors.ENDC}")
    print(f"Wersja Pythona:     {Colors.BOLD}{platform.python_version()} ({sys.executable}){Colors.ENDC}")
    
    # 1. Sprawdzenie zależności pythonowych
    print_header("STAN BIBLIOTEK PYTHON (pip)")
    
    missing_critical = []
    missing_optional = []
    installed_count = 0
    
    for pip_name, (import_name, required, desc) in DEPENDENCIES.items():
        probed = probe_import(import_name, pip_name)
        status = probed["ok"]
        
        if status:
            ver = f" {probed['version']}" if probed.get("version") else ""
            status_str = f"{Colors.GREEN}[OK] Zaimportowano{ver}{Colors.ENDC}"
            installed_count += 1
        else:
            err = f"{probed.get('error_type')}: {probed.get('error')}"
            if required:
                status_str = f"{Colors.FAIL}[BŁĄD IMPORTU] KRYTYCZNA ({err}){Colors.ENDC}"
                missing_critical.append(pip_name)
            else:
                status_str = f"{Colors.WARNING}[BŁĄD IMPORTU] Opcjonalna ({err}){Colors.ENDC}"
                missing_optional.append(pip_name)
                
        print(f" • {Colors.BOLD}{pip_name.ljust(18)}{Colors.ENDC} -> {status_str} | {desc}")
        
    # 2. Sprawdzenie zależności systemowych (szczególnie dla Linux Mint / Debian-like)
    print_header("STAN ZALEŻNOŚCI SYSTEMOWYCH")
    
    sys_missing = []
    
    # Tkinter (często brak w domyślnym pythonie na Linux Mint)
    has_tk = check_package("tkinter", "tkinter")
    if has_tk:
         print(f" • {Colors.BOLD}{'python3-tk'.ljust(18)}{Colors.ENDC} -> {Colors.GREEN}[OK] Dostępny{Colors.ENDC} | Obsługa GUI Tkinter (fallback)")
    else:
         print(f" • {Colors.BOLD}{'python3-tk'.ljust(18)}{Colors.ENDC} -> {Colors.FAIL}[BRAK]{Colors.ENDC} | Wymagany do uruchomienia okien awaryjnych i fallback")
         sys_missing.append("python3-tk")
         
    # Audio system dependencies (wymagane przez simpleaudio na Linuksie do kompilacji)
    if not check_package("simpleaudio", "simpleaudio") and is_debian_like:
        # Sprawdzamy czy są nagłówki ALSA
        # dpkg -s libasound2-dev
        has_alsa = False
        try:
            res = subprocess.run(["dpkg", "-s", "libasound2-dev"], capture_output=True, text=True)
            if "Status: install ok installed" in res.stdout:
                has_alsa = True
        except Exception:
            pass
            
        if has_alsa:
            print(f" • {Colors.BOLD}{'libasound2-dev'.ljust(18)}{Colors.ENDC} -> {Colors.GREEN}[OK] Dostępny{Colors.ENDC} | Pliki nagłówkowe dźwięku ALSA")
        else:
            print(f" • {Colors.BOLD}{'libasound2-dev'.ljust(18)}{Colors.ENDC} -> {Colors.WARNING}[BRAK]{Colors.ENDC} | Niezbędne do instalacji biblioteki dźwiękowej 'simpleaudio' z pip")
            sys_missing.append("libasound2-dev")
            sys_missing.append("python3-dev")  # Python development headers
            
    # OpenCV system dependencies (czasami brakuje OpenGL/GLX w kontenerach/minimalnych systemach)
    if not check_package("opencv-python", "cv2") and is_debian_like:
        print(f" • {Colors.BOLD}{'libgl1 & libglib'.ljust(18)}{Colors.ENDC} -> {Colors.WARNING}[Może być wymagane]{Colors.ENDC} | Standardowe biblioteki OpenGL i GLib dla OpenCV")
        # Dodajemy sugerowane
        sys_missing.append("libgl1-mesa-glx")
        sys_missing.append("libglib2.0-0")

    # Podsumowanie i porada
    print_header("PODSUMOWANIE DIAGNOSTYKI")
    
    if not missing_critical and not missing_optional:
        print(f"{Colors.GREEN}{Colors.BOLD}Sukces! Wszystkie zależności (krytyczne i opcjonalne) są poprawnie zainstalowane.{Colors.ENDC}")
        print("Możesz uruchomić aplikację: python3 timechain_app_qt.py")
        return

    if missing_critical:
        print(f"{Colors.FAIL}{Colors.BOLD}🚨 UWAGA! Brakuje krytycznych bibliotek: {', '.join(missing_critical)}{Colors.ENDC}")
        print("Aplikacja w wersji PyQt5 NIE URUCHOMI SIĘ bez tych zależności.")
    else:
        print(f"{Colors.GREEN}{Colors.BOLD}✓ Wszystkie krytyczne biblioteki są obecne.{Colors.ENDC}")
        
    if missing_optional:
        print(f"{Colors.WARNING}Wskazówka: Brakuje opcjonalnych bibliotek ({len(missing_optional)}).{Colors.ENDC}")
        print("Aplikacja uruchomi się, ale wyłączone zostaną powiązane z nimi funkcje.")
        
    # Podpowiedzi co zainstalować
    print_header("INSTRUKCJA INSTALACJI ZALEŻNOŚCI")
    
    # 1. Krok systemowy (Linux Mint / Debian / Ubuntu)
    if is_debian_like and sys_missing:
        # Filtrowanie unikalnych pakietów systemowych
        unique_sys = sorted(list(set(sys_missing)))
        print(f"{Colors.CYAN}{Colors.BOLD}KROK 1: Zainstaluj biblioteki systemowe (wymagane uprawnienia sudo):{Colors.ENDC}")
        apt_cmd = f"sudo apt update && sudo apt install -y {' '.join(unique_sys)}"
        print(f"    {Colors.BOLD}{Colors.BLUE}{apt_cmd}{Colors.ENDC}\n")
    
    # 2. Krok Python pip
    all_python_missing = missing_critical + missing_optional
    if all_python_missing:
        print(f"{Colors.CYAN}{Colors.BOLD}KROK 2: Zainstaluj biblioteki Pythona (pip dla bieżącego interpretera):{Colors.ENDC}")
        pip_cmd = f"{sys.executable} -m pip install {' '.join(all_python_missing)}"
        print(f"    {Colors.BOLD}{Colors.BLUE}{pip_cmd}{Colors.ENDC}")
        if platform.system() == "Windows":
            print(f"    Lub: {Colors.BOLD}{Colors.BLUE}py -3.12 -m pip install {' '.join(all_python_missing)}{Colors.ENDC}")
        print(f"Lub zainstaluj wszystko z pliku wymagań:")
        print(f"    {Colors.BOLD}{Colors.BLUE}{sys.executable} -m pip install -r requirements.txt{Colors.ENDC}\n")

    # Interaktywne zapytanie o automatyczną instalację
    if is_debian_like and sys_missing:
        print(f"{Colors.BOLD}Czy chcesz, aby ten skrypt spróbował zainstalować brakujące pakiety?{Colors.ENDC}")
        print(f"Skrypt spróbuje uruchomić komendy sudo dla pakietów systemowych oraz pip.")
        if _ask_install("Wybierz [y/N]: "):
            # Instalacja systemowych
            unique_sys = sorted(list(set(sys_missing)))
            print(f"\n{Colors.BOLD}Uruchamianie instalacji pakietów systemowych...{Colors.ENDC}")
            try:
                # Używamy sudo apt install
                subprocess.run(["sudo", "apt", "update"], check=True)
                subprocess.run(["sudo", "apt", "install", "-y"] + unique_sys, check=True)
                print(f"{Colors.GREEN}Pakiety systemowe zainstalowane pomyślnie.{Colors.ENDC}")
            except Exception as e:
                print(f"{Colors.FAIL}Błąd podczas instalacji pakietów systemowych: {e}{Colors.ENDC}")
                print("Proszę zainstalować je ręcznie.")
                return

            # Instalacja pip
            print(f"\n{Colors.BOLD}Uruchamianie instalacji pakietów pip...{Colors.ENDC}")
            try:
                subprocess.run([sys.executable, "-m", "pip", "install", "-r", "requirements.txt"], check=True)
                print(f"{Colors.GREEN}Biblioteki pip zainstalowane pomyślnie.{Colors.ENDC}")
            except Exception as e:
                print(f"{Colors.FAIL}Błąd podczas instalacji bibliotek pip: {e}{Colors.ENDC}")
                return
                
            print(f"\n{Colors.GREEN}{Colors.BOLD}Instalacja zakończona! Uruchom ponownie ten skrypt diagnostyczny, aby zweryfikować.{Colors.ENDC}")
        else:
            print("\nInstalacja automatyczna pominięta. Uruchom powyższe polecenia ręcznie.")
    else:
        # Brak pakietów systemowych do zainstalowania, tylko pip
        if all_python_missing:
            if _ask_install("Czy chcesz automatycznie zainstalować brakujące biblioteki z pip? [y/N]: "):
                try:
                    subprocess.run([sys.executable, "-m", "pip", "install", "-r", "requirements.txt"], check=True)
                    print(f"{Colors.GREEN}Biblioteki pip zainstalowane pomyślnie.{Colors.ENDC}")
                except Exception as e:
                    print(f"{Colors.FAIL}Błąd podczas instalacji: {e}{Colors.ENDC}")
            else:
                print("\nPominięto.")

if __name__ == "__main__":
    main()
