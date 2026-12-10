; Inno Setup script for Utter (https://jrsoftware.org/isinfo.php).
; 1. Double-click "Build Utter.exe.bat" so dist\Utter\Utter.exe exists.
; 2. Open this file in Inno Setup and press Compile (or run: iscc installer.iss).
; The installer is written to dist\Utter-Setup-<version>.exe.
; Keep AppVersion equal to __version__ in utter\__init__.py (a test checks this).

#define AppName "Utter"
#define AppVersion "1.0.0"
#define AppExe "Utter.exe"

[Setup]
AppId={{FDC07FB8-E567-48F8-B07E-C6CD6BCB101D}
AppName={#AppName}
AppVersion={#AppVersion}
AppPublisher=Utter
AppPublisherURL=https://github.com/realayushsahu-ux/Utter-Flow
DefaultDirName={localappdata}\Programs\{#AppName}
DefaultGroupName={#AppName}
DisableProgramGroupPage=yes
; Per-user install: no admin prompt, matches the per-user startup entry Utter writes.
PrivilegesRequired=lowest
OutputDir=dist
OutputBaseFilename=Utter-Setup-{#AppVersion}
SetupIconFile=utter\ui\icon.ico
UninstallDisplayIcon={app}\{#AppExe}
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
; Close a running Utter before files are replaced or removed.
CloseApplications=yes

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; Flags: unchecked
Name: "startup"; Description: "Start Utter when Windows starts"; Flags: unchecked

[Files]
Source: "dist\Utter\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\{#AppName}"; Filename: "{app}\{#AppExe}"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\{#AppExe}"; Tasks: desktopicon

[Registry]
; Same value name and arguments Utter's own "Launch at startup" setting uses.
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueType: string; ValueName: "Utter"; ValueData: """{app}\{#AppExe}"" --minimized"; Tasks: startup; Flags: uninsdeletevalue

[Run]
Filename: "{app}\{#AppExe}"; Description: "Start Utter now"; Flags: nowait postinstall skipifsilent

[UninstallRun]
Filename: "{cmd}"; Parameters: "/C taskkill /IM {#AppExe} /F"; Flags: runhidden; RunOnceId: "StopUtter"

[UninstallDelete]
; Settings and history in %APPDATA%\Utter are kept on purpose; delete that folder by hand to remove them.
Type: filesandordirs; Name: "{app}"

[Code]
// Remove the startup entry even when it was turned on from Utter's Settings, not by this installer.
procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
begin
  if CurUninstallStep = usPostUninstall then
    RegDeleteValue(HKEY_CURRENT_USER, 'Software\Microsoft\Windows\CurrentVersion\Run', 'Utter');
end;
