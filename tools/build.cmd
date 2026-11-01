@echo off
rem Builds xihdui's HD files on this PC from your copy of the game and your fonts (see README.md), and puts them in
rem this folder, with the Python that comes with it (the python folder; else an installed Python 3.10 or later with
rem numpy and Pillow). Run it again after updating xihdui.
rem   build.cmd                    asks for any font not chosen yet, then builds what is out of date
rem   build.cmd --fonts ask        asks for every font again
rem   build.cmd --force            builds everything again
setlocal
cd /d "%~dp0"
set PY=
rem (XIHDUI_PYTHON: a python.exe of your choice)
if defined XIHDUI_PYTHON set PY="%XIHDUI_PYTHON%"
if not defined PY if exist "%~dp0python\python.exe" set PY="%~dp0python\python.exe"
if not defined PY py -3 -c "" >nul 2>nul && set PY=py -3
if not defined PY python -c "" >nul 2>nul && set PY=python
if not defined PY (
    echo Python 3 is not installed. Install it from https://www.python.org/downloads/ ^(tick "Add python.exe to PATH"^),
    echo then run build.cmd again.
    pause
    exit /b 1
)
%PY% -I builder\tools\build.py --install "%~dp0." --work "%~dp0build" %*
set R=%errorlevel%
if /i "%~1"=="--from-game" (if not "%R%"=="0" pause) else pause
exit /b %R%
