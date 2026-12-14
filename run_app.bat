@echo off
title SynaptoPulse Web App Server
echo ===================================================
echo   Starting SynaptoPulse DBMS Learning Platform
echo ===================================================
cd /d "%~dp0"

if exist "%~dp0.venv\Scripts\python.exe" (
    "%~dp0.venv\Scripts\python.exe" app.py
) else if exist "%~dp0..\DBMS 2\.venv\Scripts\python.exe" (
    "%~dp0..\DBMS 2\.venv\Scripts\python.exe" app.py
) else (
    where python >nul 2>&1 && (
        python app.py
    ) || (
        py app.py
    )
)
pause
