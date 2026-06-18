
$Version = $(git describe --tags --abbrev=0)

.\venv\Scripts\activate

pyinstaller .\EasyLas.spec

compress-Archive -Path ".\dist\EasyLas" -DestinationPath ".\dist\EasyLas$Version.zip" -Force

