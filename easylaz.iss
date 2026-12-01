; Inno Setup script for EasyLaz. build.ps1 compiles it after the Nuitka build:
;   ISCC /DAppVersion=1.1.0.dev0 /DFileVersion=1.1.0 easylaz.iss
; Installs release\easylaz to Program Files, with a Start-menu shortcut,
; an optional desktop shortcut and easylaz-cli on PATH.

#ifndef AppVersion
  #define AppVersion "0.0.0"
#endif
#ifndef FileVersion
  #define FileVersion "0.0.0"
#endif

#define EnvKey "SYSTEM\CurrentControlSet\Control\Session Manager\Environment"

[Setup]
; AppId identifies the installation for upgrades and uninstall: never change it
AppId={{494D7AA9-26FD-4ED2-851E-27E43D529A4E}
AppName=EasyLaz
AppVersion={#AppVersion}
AppVerName=EasyLaz {#AppVersion}
VersionInfoVersion={#FileVersion}
DefaultDirName={autopf}\EasyLaz
DefaultGroupName=EasyLaz
DisableProgramGroupPage=yes
PrivilegesRequired=admin
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
ChangesEnvironment=yes
SetupIconFile=resources\icons\easylaz-logo.png.ico
UninstallDisplayIcon={app}\easylaz.exe
UninstallDisplayName=EasyLaz
WizardStyle=modern
Compression=lzma2
SolidCompression=yes
OutputDir=release
OutputBaseFilename=easylaz-{#AppVersion}-setup

[Tasks]
Name: "addtopath"; Description: "Add easylaz-cli to PATH"
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[Files]
Source: "release\easylaz\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\EasyLaz"; Filename: "{app}\easylaz.exe"
Name: "{autodesktop}\EasyLaz"; Filename: "{app}\easylaz.exe"; Tasks: desktopicon

[Registry]
Root: HKLM; Subkey: "{#EnvKey}"; ValueType: expandsz; ValueName: "Path"; ValueData: "{olddata};{app}"; \
    Tasks: addtopath; Check: NeedsAddPath('{app}')

[Run]
Filename: "{app}\easylaz.exe"; Description: "{cm:LaunchProgram,EasyLaz}"; Flags: nowait postinstall skipifsilent

[Code]
const
  EnvKey = '{#EnvKey}';

function NeedsAddPath(Dir: string): Boolean;
var
  Paths: string;
begin
  Dir := ExpandConstant(Dir);
  if not RegQueryStringValue(HKLM, EnvKey, 'Path', Paths) then
    Result := True
  else
    Result := Pos(';' + Uppercase(Dir) + ';', ';' + Uppercase(Paths) + ';') = 0;
end;

procedure RemovePath(Dir: string);
var
  Paths: string;
  P: Integer;
begin
  if not RegQueryStringValue(HKLM, EnvKey, 'Path', Paths) then
    exit;
  P := Pos(';' + Uppercase(Dir) + ';', ';' + Uppercase(Paths) + ';');
  if P = 0 then
    exit;
  // P is where Dir starts in Paths; also remove the ';' that separates it
  if P > 1 then
    Delete(Paths, P - 1, Length(Dir) + 1)
  else
    Delete(Paths, 1, Length(Dir) + 1);
  RegWriteExpandStringValue(HKLM, EnvKey, 'Path', Paths);
end;

procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
begin
  if CurUninstallStep = usUninstall then
    RemovePath(ExpandConstant('{app}'));
end;
