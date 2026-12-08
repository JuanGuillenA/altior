#define MyAppName "ALTIOR"
#define MyAppVersion "0.68.0-rc14"
#define MyAppPublisher "ALTIOR"
#define MyAppExeName "ALTIOR.exe"

[Setup]
AppId={{8A04B2E0-55F7-4E90-A7C2-5A1700000037}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName={autopf}\ALTIOR
DefaultGroupName=ALTIOR
OutputDir=..\dist\installer
OutputBaseFilename=ALTIOR-Setup-v{#MyAppVersion}
Compression=lzma
SolidCompression=yes
WizardStyle=modern
PrivilegesRequired=lowest
ArchitecturesInstallIn64BitMode=x64
UninstallDisplayIcon={app}\{#MyAppExeName}

[Tasks]
Name: "desktopicon"; Description: "Crear acceso directo en el escritorio"; Flags: unchecked

[Files]
Source: "..\dist\ALTIOR.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\README.md"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\docs\MANUAL_USUARIO_ES.pdf"; DestDir: "{app}\manual"; Flags: ignoreversion

[Icons]
Name: "{group}\ALTIOR"; Filename: "{app}\{#MyAppExeName}"
Name: "{autodesktop}\ALTIOR"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "Abrir ALTIOR"; Flags: postinstall nowait skipifsilent
