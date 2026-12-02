# Packages build\easylaz (made by build.ps1) into release\<version>: the
# installer and a portable zip. Run it alone to repackage without rebuilding.
$ErrorActionPreference = "Stop"

# Windows file/product version must be numeric: 1.1.0.dev0 -> 1.1.0
$PyVersion = (Select-String -Path "src\easylaz\__init__.py" -Pattern '__version__ = "(.+)"').Matches[0].Groups[1].Value
$FileVersion = ($PyVersion -replace '^(\d+(\.\d+)*).*', '$1')

if (-not (Test-Path "build\easylaz")) { throw "build\easylaz not found: run build.ps1 first" }

# Release artifacts go to release\<version>: the installer and a portable zip
$ReleaseDir = "release\$PyVersion"
New-Item -ItemType Directory -Path $ReleaseDir -Force | Out-Null

Compress-Archive -Path "build\easylaz" -DestinationPath "$ReleaseDir\easylaz-$PyVersion-portable.zip" -Force

# Installer: Inno Setup's ISCC from PATH or a default install folder
$Iscc = (Get-Command ISCC.exe -ErrorAction SilentlyContinue).Source
if (-not $Iscc) {
    $Iscc = @(
        "$env:ProgramFiles\Inno Setup 7\ISCC.exe",
        "${env:ProgramFiles(x86)}\Inno Setup 7\ISCC.exe",
        "$env:LOCALAPPDATA\Programs\Inno Setup 7\ISCC.exe"
    ) | Where-Object { Test-Path $_ } | Select-Object -First 1
}
if (-not $Iscc) { throw "ISCC.exe not found: install Inno Setup 7 or add it to PATH" }

& $Iscc "/DMyAppVersion=$PyVersion" "/DMyFileVersion=$FileVersion" easylaz.iss
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
