$ErrorActionPreference = "Stop"

# Windows file/product version must be numeric: 1.1.0.dev0 -> 1.1.0
$PyVersion = (Select-String -Path "src\easylaz\__init__.py" -Pattern '__version__ = "(.+)"').Matches[0].Groups[1].Value
$FileVersion = ($PyVersion -replace '^(\d+(\.\d+)*).*', '$1')

$Common = @(
    "--mode=standalone",
    "--enable-plugin=pyside6",
    "--include-data-dir=resources=resources",
    "--windows-icon-from-ico=resources\icons\easylaz-logo.png.ico",
    "--product-name=EasyLaz",
    "--product-version=$FileVersion",
    "--file-version=$FileVersion",
    "--assume-yes-for-downloads"
)

# CLI keeps its console, the GUI gets none. Both follow the same imports
# (cmd.py imports the GUI for `easylaz-cli gui`), so they need the same libraries.
uv run --extra build python -m nuitka @Common `
    --output-dir=build --output-filename=easylaz-cli `
    --file-description="EasyLaz command line" `
    src\easylaz\cmd.py
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

uv run --extra build python -m nuitka @Common `
    --output-dir=build --output-filename=easylaz `
    --windows-console-mode=disable `
    --file-description="EasyLaz" `
    src\easylaz\gui.py
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

# Merge both builds into build\easylaz, the latest build
if (Test-Path "build\easylaz") { Remove-Item "build\easylaz" -Recurse -Force }
New-Item -ItemType Directory -Path "build\easylaz" | Out-Null
Copy-Item -Path "build\gui.dist\*" -Destination "build\easylaz" -Recurse -Force
Copy-Item -Path "build\cmd.dist\*" -Destination "build\easylaz" -Recurse -Force

# Package the build into release\<version>
& "$PSScriptRoot\package.ps1"
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
