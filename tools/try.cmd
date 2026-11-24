@echo off
rem One piece of art made again, scored and shown beside the game's (tools\try.py says how; CONTRIBUTING.md).
rem   try.cmd --list        try.cmd barcaps        try.cmd barcaps --with mine.png
setlocal
set T=%~dp0try.py
if exist "%~dp0builder\tools\try.py" set T=%~dp0builder\tools\try.py
set PY=
if defined XIHDUI_PYTHON set PY="%XIHDUI_PYTHON%"
if not defined PY if exist "%~dp0python\python.exe" set PY="%~dp0python\python.exe"
if not defined PY python -c "import numpy, PIL" >nul 2>nul && set PY=python
if not defined PY py -3 -c "import numpy, PIL" >nul 2>nul && set PY=py -3
if not defined PY (
    echo Python 3.10 or later with numpy and Pillow is needed: python -m pip install numpy pillow
    exit /b 1
)
%PY% -I "%T%" %*
exit /b %errorlevel%
