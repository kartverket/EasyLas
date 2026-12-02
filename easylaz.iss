; Inno Setup script for EasyLaz. package.ps1 compiles it after the Nuitka build:
;   ISCC /DMyAppVersion=1.1.0.dev0 /DMyFileVersion=1.1.0 easylaz.iss

#define MyAppName "EasyLaz"
#ifndef MyAppVersion
#define MyAppVersion "0.0.0"
#endif
#ifndef MyFileVersion
#define MyFileVersion "0.0.0"
#endif
#define MyAppPublisher "Kartverket"
#define MyAppExeName "easylaz.exe"

[Setup]
; AppId identifies the installation for upgrades and uninstall: never change it
AppId={{494D7AA9-26FD-4ED2-851E-27E43D529A4E}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
VersionInfoVersion={#MyFileVersion}

DefaultDirName={autopf}\{#MyAppName}
DefaultGroupName={#MyAppName}

OutputDir=release\{#MyAppVersion}
OutputBaseFilename=easylaz-{#MyAppVersion}-setup

Compression=lzma2
SolidCompression=yes

ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible

SetupIconFile=resources\icons\easylaz-logo.png.ico
UninstallDisplayIcon={app}\{#MyAppExeName}

[Files]
Source: "build\easylaz\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; GroupDescription: "Additional shortcuts:"; Flags: unchecked

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "Launch {#MyAppName}"; Flags: nowait postinstall skipifsilent
