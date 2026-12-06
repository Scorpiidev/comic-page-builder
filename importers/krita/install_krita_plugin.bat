@echo off
rem Copies the Comic Hub importer into Krita's plugin folder.
rem Run it again after pulling a new version. Krita must be closed.
set "SRC=%~dp0"
set "DEST=%APPDATA%\krita\pykrita"
if not exist "%DEST%" mkdir "%DEST%"
copy /Y "%SRC%comichub_import.desktop" "%DEST%\" >nul
robocopy "%SRC%comichub_import" "%DEST%\comichub_import" /MIR /XD __pycache__ /NFL /NDL /NJH /NJS >nul
echo Installed into %DEST%
echo.
echo First time only: in Krita, Settings - Configure Krita - Python Plugin Manager,
echo tick "Comic Hub Import", then restart Krita.
echo The menu items are in Tools - Scripts.
pause
