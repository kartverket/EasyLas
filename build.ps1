
$Version = $(git describe --tags --abbrev=0)

.\venv\Scripts\activate

pyinstaller .\easylaz.spec

compress-Archive -Path ".\dist\easylaz" -DestinationPath ".\dist\easylaz$Version.zip" -Force

