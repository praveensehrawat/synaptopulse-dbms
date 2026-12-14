@echo off
title SynaptoPulse Web App
cd /d "%~dp0"
echo ========================================================
echo  Starting SynaptoPulse DBMS Platform...
echo ========================================================
start http://127.0.0.1:5000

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
