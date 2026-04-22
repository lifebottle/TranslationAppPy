@echo off
echo === TranslationApp Build ===
echo.

REM Prefer Python 3.11 or 3.12 via the py launcher (PyInstaller requires these).
REM Python 3.13+ is not yet fully supported by PyInstaller.
set PY=
py -3.11 --version >nul 2>&1 && set PY=py -3.11
if "%PY%"=="" py -3.12 --version >nul 2>&1 && set PY=py -3.12

if "%PY%"=="" (
    echo ERROR: Python 3.11 or 3.12 is required to build the app.
    echo PyInstaller does not yet support Python 3.13 or newer.
    echo.
    echo Install Python 3.11 from: https://www.python.org/downloads/release/python-3119/
    echo Make sure to tick "Add Python to PATH" during install.
    pause
    exit /b 1
)

echo Using: %PY%
echo.

REM Install/upgrade PyInstaller
echo Installing PyInstaller...
%PY% -m pip install --upgrade pyinstaller
if errorlevel 1 (
    echo ERROR: Failed to install PyInstaller.
    pause
    exit /b 1
)

REM Install app dependencies
echo Installing dependencies...
%PY% -m pip install -r requirements.txt
if errorlevel 1 (
    echo ERROR: Failed to install dependencies.
    pause
    exit /b 1
)

REM Clean previous build
echo Cleaning previous build...
if exist dist\TranslationApp rmdir /s /q dist\TranslationApp
if exist build\TranslationApp rmdir /s /q build\TranslationApp

REM Build
echo Building...
%PY% -m PyInstaller TranslationApp.spec
if errorlevel 1 (
    echo ERROR: Build failed.
    pause
    exit /b 1
)

REM Copy Python DLLs next to the exe so Windows can find them
echo Copying Python DLLs to dist root...
for %%f in (dist\TranslationApp\_internal\python3*.dll) do copy "%%f" dist\TranslationApp\ >nul

echo.
echo === Build complete ===
echo Output is in: dist\TranslationApp\
echo Share that folder with users - they run TranslationApp.exe inside it.
echo.
pause
