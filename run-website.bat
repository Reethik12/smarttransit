@echo off
setlocal EnableExtensions

set "ROOT=%~dp0"
set "BACKEND=%ROOT%backend"
set "FRONTEND=%ROOT%frontend"
set "URL=http://127.0.0.1:3000/"
set "CODEX_NODE=%USERPROFILE%\.cache\codex-runtimes\codex-primary-runtime\dependencies\node\bin\node.exe"
set "CODEX_PY=%USERPROFILE%\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe"

title Chennai MTC Route Finder
echo.
echo ================================================
echo   Chennai MTC Route Finder
echo   688 Routes + Stop Search + Route Maps + ETA
echo ================================================
echo.

if exist "%CODEX_NODE%" (
  set "NODE_CMD=%CODEX_NODE%"
) else (
  where node >nul 2>nul
  if errorlevel 1 (
  echo [ERROR] Node.js was not found. Install Node.js and run this file again.
  pause
  exit /b 1
  )
  set "NODE_CMD=node"
)

if exist "%CODEX_PY%" (
  set "PYTHON_CMD=%CODEX_PY%"
) else (
  where py >nul 2>nul
  if not errorlevel 1 (
    set "PYTHON_CMD=py"
  ) else (
    where python >nul 2>nul
    if errorlevel 1 (
    echo [ERROR] Python was not found. Install Python 3 and run this file again.
    pause
    exit /b 1
    )
    set "PYTHON_CMD=python"
  )
)

if not exist "%ROOT%data\stopdata.csv" (
  echo [ERROR] Missing data\stopdata.csv
  pause
  exit /b 1
)

if not exist "%ROOT%data\routedata1.csv" (
  echo [ERROR] Missing data\routedata1.csv
  pause
  exit /b 1
)

echo Starting Python backend on http://127.0.0.1:8010 ...
start "Chennai MTC Backend" /D "%BACKEND%" cmd /k "%PYTHON_CMD% app.py"

echo Starting Node frontend on %URL% ...
start "Chennai Transit Frontend" /D "%FRONTEND%" cmd /k ""%NODE_CMD%" server.js"

echo.
echo Website is starting at %URL%
echo Keep the backend and frontend windows open.
echo.
timeout /t 2 >nul
start "" "%URL%"

endlocal
