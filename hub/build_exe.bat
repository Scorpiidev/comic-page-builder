@echo off
rem Double-click to build ComicHub.exe on this PC (takes a minute or two).
rem The result is the folder dist\ComicHub: keep the whole folder together,
rem and start ComicHub.exe inside it (pin it to Start or the taskbar).
cd /d "%~dp0.."
python -m pip install -r hub\requirements.txt pyinstaller || (echo Couldn't install the build tools. & pause & exit /b 1)
python -m PyInstaller -y hub\ComicHub.spec || (echo The build failed, see above. & pause & exit /b 1)
echo.
echo Done: %CD%\dist\ComicHub\ComicHub.exe
explorer dist\ComicHub
pause
