; ==============================================================================
; Veritas Timechain Suite (v21.7.0) — Inno Setup 6.3+ / Inno 7
; Instalator Windows 11 / Windows 10 x64
;
; Wejscie:  dist\VeritasTimechain\*
;           dist\VeritasScreensaver.scr  (opcjonalnie, po 08_build_screensaver.bat)
; Wyjscie:  dist_installer\VeritasTimechain_Setup_v21.7.0.exe
;
; Funkcje:
;   - Bundle PyInstaller (dual-chain wallet, glass terminal, screensaver hooks)
;   - Opcjonalny wygaszacz .SCR
;   - Skrót pulpitu / autostart
;   - VC++ Redistributable (check + cicha instalacja jesli dołączony)
;   - PL / EN
; ==============================================================================

#define MyAppName "Veritas Timechain Suite"
#define MyAppShortName "Veritas Timechain"
#ifndef MyAppVersion
  #define MyAppVersion "21.7.0"
#endif
#ifndef MyAppNumericVersion
  #define MyAppNumericVersion "21.7.0.0"
#endif
#define MyAppPublisher "Veritas Protocol Network / Wojciech 'adepthus' Durmaj"
; TODO(maintainer): verify that veritas-protocol.network is registered and controlled by the project
; before publishing an installer that points users to it. Domain left unchanged on purpose.
#define MyAppURL "https://veritas-protocol.network"
#define MyAppExeName "VeritasTimechain.exe"
#define MyScreensaverName "VeritasScreensaver.scr"
#define RepoRoot ".."

[Setup]
AppId={{8B5CF6A1-7A76-4A10-B110-A0DE9D05C026}}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppVerName={#MyAppName} v{#MyAppVersion}
AppPublisher={#MyAppPublisher}
AppPublisherURL={#MyAppURL}
AppSupportURL={#MyAppURL}
AppUpdatesURL={#MyAppURL}

DefaultDirName={autopf}\{#MyAppShortName}
DefaultGroupName={#MyAppShortName}
SourceDir={#RepoRoot}
OutputDir=dist_installer
OutputBaseFilename=VeritasTimechain_Setup_v{#MyAppVersion}

Compression=lzma2/ultra64
SolidCompression=yes

WizardStyle=modern
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
MinVersion=10.0
CloseApplications=yes
RestartApplications=no
UninstallDisplayIcon={app}\{#MyAppExeName}

#if FileExists(RepoRoot + "\celtic_knot.ico")
SetupIconFile=celtic_knot.ico
#endif

#if FileExists(RepoRoot + "\LICENSE")
LicenseFile=LICENSE
#endif

VersionInfoVersion={#MyAppNumericVersion}
VersionInfoCompany={#MyAppPublisher}
VersionInfoDescription={#MyAppName} Installer (Windows 11 x64)
VersionInfoProductName={#MyAppName}
VersionInfoProductVersion={#MyAppNumericVersion}
VersionInfoCopyright=Copyright (C) 2024-2026 {#MyAppPublisher}

#if Ver >= 0x06030000
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
#else
ArchitecturesInstallIn64BitMode=x64
#endif

[Languages]
Name: "polish"; MessagesFile: "compiler:Languages\Polish.isl"
Name: "english"; MessagesFile: "compiler:Default.isl"

[Messages]
polish.WelcomeLabel2=Kreator zainstaluje aplikacje [name/ver] na Twoim komputerze.%n%nVeritas Timechain Suite — suwerenny pakiet Bitcoin: Dual-Chain Intent Wallet, Glass Terminal (PyBlock/Miner), wygaszacz GPU, Taproot/Schnorr BIP-86.%n%nZalecamy zamkniecie innych aplikacji przed kontynuowaniem.
english.WelcomeLabel2=This will install [name/ver] on your computer.%n%nVeritas Timechain Suite — sovereign Bitcoin desktop: Dual-Chain Intent Wallet, Glass Terminal (PyBlock/Miner), GPU screensaver, Taproot/Schnorr BIP-86.%n%nIt is recommended that you close all other applications before continuing.

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"
Name: "startupicon"; Description: "Uruchamiaj przy starcie systemu Windows / Launch at Windows startup"; Flags: unchecked
#if FileExists(RepoRoot + "\dist\VeritasScreensaver.scr")
Name: "installscreensaver"; Description: "Zainstaluj wygaszacz ekranu Veritas (.SCR) / Install Veritas screensaver"; Flags: unchecked
#endif

[Files]
; Glowny bundle PyInstaller
Source: "dist\VeritasTimechain\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

; Opcjonalny wygaszacz (budowany przez 08_build_screensaver.bat)
#if FileExists(RepoRoot + "\dist\VeritasScreensaver.scr")
Source: "dist\VeritasScreensaver.scr"; DestDir: "{app}"; Flags: ignoreversion
#endif

; Visual C++ Redistributable (opcjonalnie dolaczony do bundle)
#if FileExists(RepoRoot + "\dist\VeritasTimechain\vc_redist.x64.exe")
Source: "dist\VeritasTimechain\vc_redist.x64.exe"; DestDir: "{tmp}"; Flags: deleteafterinstall
#endif

[Icons]
Name: "{group}\{#MyAppShortName}"; Filename: "{app}\{#MyAppExeName}"; WorkingDir: "{app}"; Comment: "Uruchom {#MyAppName}"
Name: "{group}\Odinstaluj {#MyAppShortName}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#MyAppShortName}"; Filename: "{app}\{#MyAppExeName}"; WorkingDir: "{app}"; Tasks: desktopicon
Name: "{userstartup}\{#MyAppShortName}"; Filename: "{app}\{#MyAppExeName}"; WorkingDir: "{app}"; Tasks: startupicon

[Run]
#if FileExists(RepoRoot + "\dist\VeritasTimechain\vc_redist.x64.exe")
Filename: "{tmp}\vc_redist.x64.exe"; Parameters: "/install /quiet /norestart"; StatusMsg: "Instalacja Visual C++ Redistributable 2015-2022..."; Flags: waituntilterminated skipifsilent; Check: VCRedistNeeded
#endif
; Opcjonalna rejestracja wygaszacza (kopiuj do System32 wymaga admin — tu tylko otwarcie folderu app)
#if FileExists(RepoRoot + "\dist\VeritasScreensaver.scr")
Filename: "explorer.exe"; Parameters: "/select,""{app}\{#MyScreensaverName}"""; Description: "Pokaz wygaszacz (.SCR) — PPM Install / Show screensaver file"; Flags: nowait postinstall skipifsilent unchecked; Tasks: installscreensaver
#endif
Filename: "{app}\{#MyAppExeName}"; Description: "{cm:LaunchProgram,{#StringChange(MyAppShortName, '&', '&&')}}"; Flags: nowait postinstall skipifsilent

[UninstallDelete]
Type: files; Name: "{app}\*.log"
Type: files; Name: "{app}\*.tmp"
Type: files; Name: "{app}\*.pyc"
Type: files; Name: "{app}\{#MyScreensaverName}"
Type: dirifempty; Name: "{app}\__pycache__"
Type: dirifempty; Name: "{app}\locales"

[Code]
function VCRedistNeeded: Boolean;
var
  RegValue: String;
begin
  Result := True;
  if RegQueryStringValue(HKLM, 'SOFTWARE\Microsoft\VisualStudio\14.0\VC\Runtimes\x64', 'Version', RegValue) then
  begin
    Result := False;
  end;
end;

procedure InitializeWizard;
begin
end;

procedure CurStepChanged(CurStep: TSetupStep);
var
  ResultCode: Integer;
begin
  if CurStep = ssPostInstall then
  begin
    if not Exec(ExpandConstant('{app}\{#MyAppExeName}'), '--selftest', '', SW_HIDE, ewWaitUntilTerminated, ResultCode) then
      RaiseException('Nie udało się uruchomić weryfikacji instalacji (--selftest).');
    if ResultCode <> 0 then
      RaiseException('Weryfikacja instalacji nie powiodła się (kod ' + IntToStr(ResultCode) + '). Instalacja jest uszkodzona. Zobacz %LOCALAPPDATA%\VeritasTimechain\startup_error.log');
  end;
end;
