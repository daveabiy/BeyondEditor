@echo off
rem SPDX-License-Identifier: AGPL-3.0-or-later
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    echo ERROR: Create a Windows virtual environment first: python -m venv .venv
    exit /b 1
)
set "PYTHONUTF8=1"
rem Honor values already set in the environment (e.g. by the setup wizard); fall back to demo defaults.
if not defined BEYONDEDITOR_PROJECT set "BEYONDEDITOR_PROJECT=%CD%\demo"
if not defined BEYONDEDITOR_HOME set "BEYONDEDITOR_HOME=%CD%\.beyondeditor-local"
if not defined BEYONDEDITOR_PORT set "BEYONDEDITOR_PORT=18765"
if /i "%~1"=="--stop" (
    for /f "tokens=5" %%p in ('netstat -ano -p tcp ^| findstr /c:":%BEYONDEDITOR_PORT%" ^| findstr LISTENING') do (
        echo Stopping BeyondEditor server, PID %%p
        taskkill /PID %%p /T /F
    )
    exit /b 0
)
rem If the port is busy, try the next few ports (same idea as run.sh).
for /l %%p in (0,1,5) do (
    set /a "TRY_PORT=%BEYONDEDITOR_PORT%+%%p"
    netstat -ano | findstr /c:":%TRY_PORT% " | findstr LISTENING >nul 2>&1 || goto portfound
)
echo ERROR: ports %BEYONDEDITOR_PORT%-%TRY_PORT% are all in use. Stop the old server or set BEYONDEDITOR_PORT.
exit /b 1
:portfound
set "BEYONDEDITOR_PORT=%TRY_PORT%"
for %%d in ("%BEYONDEDITOR_PROJECT%") do set "PROJECT_DIR=%%~dxd"
if /i "%~1"=="--dr" (
    ".venv\Scripts\python.exe" -m beyondeditor.doctor --project "%PROJECT_DIR%" --port %BEYONDEDITOR_PORT%
    if errorlevel 1 exit /b %errorlevel%
)
if /i "%~1"=="--fg" (
    echo Open http://127.0.0.1:%BEYONDEDITOR_PORT% after the server starts. Press Ctrl+C to stop.
    ".venv\Scripts\python.exe" -u beyondeditor\server.py --port %BEYONDEDITOR_PORT%
    exit /b %errorlevel%
)
rem Default: start in the background so the terminal is free.
rem Server output is streamed here until it is ready, then the terminal is released.
if not exist "%BEYONDEDITOR_HOME%" mkdir "%BEYONDEDITOR_HOME%"
set "LOG=%BEYONDEDITOR_HOME%\server.log"
if exist "%LOG%" del "%LOG%"
start "BeyondEditor" /min cmd /c "set PYTHONUTF8=1&& ".venv\Scripts\python.exe" -u beyondeditor\server.py --port %BEYONDEDITOR_PORT% > "%LOG%" 2>&1"
echo Waiting for the server to start...
set "READY="
for /l %%i in (1,1,30) do (
    if not defined READY (
        timeout /t 1 /nobreak >nul
        if exist "%LOG%" findstr /c:"Active LLM Backend" "%LOG%" >nul 2>&1 && set "READY=1"
    )
)
if exist "%LOG%" type "%LOG%"
if defined READY (
    echo.
    echo   BeyondEditor is running:  http://127.0.0.1:%BEYONDEDITOR_PORT%
    echo.
) else (
    echo Server did not report ready within 30 seconds. It may still be starting; check %LOG% for errors.
)
echo The server window is minimized. To stop it, run: run-demo.cmd --stop
exit /b 0
