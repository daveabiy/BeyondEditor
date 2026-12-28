@echo off
rem SPDX-License-Identifier: AGPL-3.0-or-later
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    echo ERROR: Create a Windows virtual environment first: python -m venv .venv
    exit /b 1
)
set "PYTHONUTF8=1"
set "BEYONDEDITOR_PROJECT=%CD%\demo"
set "BEYONDEDITOR_PORT=18765"
set "BEYONDEDITOR_HOME=%CD%\.beyondeditor-local"
".venv\Scripts\python.exe" -m beyondeditor.doctor --project demo --port %BEYONDEDITOR_PORT%
if errorlevel 1 exit /b %errorlevel%
echo Open http://127.0.0.1:%BEYONDEDITOR_PORT% after the server starts. Press Ctrl+C to stop.
".venv\Scripts\python.exe" -u beyondeditor\server.py --port %BEYONDEDITOR_PORT%
exit /b %errorlevel%
