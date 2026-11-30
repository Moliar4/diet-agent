@echo off
setlocal
cd /d "%~dp0"

rem Python interpreter of the conda env used by the backend.
rem It is called directly instead of "conda activate", because
rem "conda activate" needs "conda init" and fails in a fresh cmd window.
rem To use another env or another machine, change only the next line.
set "PYTHON_EXE=D:\Anaconda\envs\datatask\python.exe"
set "BACKEND_PORT=8000"

if not exist "%PYTHON_EXE%" (
    echo [ERROR] Python not found: %PYTHON_EXE%
    echo         Edit this file and set PYTHON_EXE to the python.exe inside your conda env.
    pause
    exit /b 1
)

netstat -ano | findstr /R /C:":%BACKEND_PORT% .*LISTENING" >nul
if not errorlevel 1 echo [WARN] Port %BACKEND_PORT% is already in use. Close the program using it first.
netstat -ano | findstr /R /C:":5173 .*LISTENING" >nul
if not errorlevel 1 echo [WARN] Port 5173 is already in use. The frontend will pick another port such as 5174.

echo [1/2] Starting backend ... API docs: http://127.0.0.1:%BACKEND_PORT%/docs
start "diet-agent backend" /d "%~dp0" cmd /k ""%PYTHON_EXE%" -m uvicorn backend.main:app --reload --port %BACKEND_PORT%"

echo [2/2] Starting frontend ... page: http://localhost:5173
start "diet-agent frontend" /d "%~dp0frontend" cmd /k "npm run dev"

echo.
echo Two windows have been opened. When the backend window shows
echo "Application startup complete", open http://localhost:5173 in a browser.
echo Demo account: demo / demo123. Close a window to stop that service.
echo.
pause
