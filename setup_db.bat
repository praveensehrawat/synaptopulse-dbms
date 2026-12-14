@echo off
title SynaptoPulse Database Initializer
echo ===================================================
echo   Initializing SynaptoPulse Relational Database
echo ===================================================
cd /d "%~dp0"

if exist "%~dp0.venv\Scripts\python.exe" (
    "%~dp0.venv\Scripts\python.exe" init_db.py
) else if exist "%~dp0..\DBMS 2\.venv\Scripts\python.exe" (
    "%~dp0..\DBMS 2\.venv\Scripts\python.exe" init_db.py
) else (
    where python >nul 2>&1 && (
        python init_db.py
    ) || (
        py init_db.py
    )
)
pause
