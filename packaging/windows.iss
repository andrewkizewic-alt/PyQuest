; Makes PyQuest-Setup.exe with Inno Setup. Run it through:  python tools/make_installer.py
#ifndef AppVersion
  #define AppVersion "1.0.0"
#endif

[Setup]
; Never change AppId: it's how an update finds the old version.
AppId={{6E2C2E0B-5D0F-4B0A-9B7C-6C1E7F3B9A41}
AppName=PyQuest
AppVersion={#AppVersion}
AppPublisher=PyQuest
DefaultDirName={autopf}\PyQuest
DefaultGroupName=PyQuest
DisableProgramGroupPage=yes
; Installs for just this person, so it doesn't need an administrator.
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
OutputDir=..\dist
OutputBaseFilename=PyQuest-Setup
SetupIconFile=..\pyquest.ico
UninstallDisplayIcon={app}\PyQuest.exe
Compression=lzma2
SolidCompression=yes
WizardStyle=modern

[Tasks]
Name: "desktopicon"; Description: "Put a PyQuest icon on the desktop"

[InstallDelete]
; Clear out the old version's files before an update. Progress is kept somewhere else.
Type: filesandordirs; Name: "{app}\_internal"

[Files]
Source: "..\dist\PyQuest\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion

[Icons]
Name: "{autoprograms}\PyQuest"; Filename: "{app}\PyQuest.exe"
Name: "{autodesktop}\PyQuest"; Filename: "{app}\PyQuest.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\PyQuest.exe"; Description: "Open PyQuest"; Flags: nowait postinstall skipifsilent
