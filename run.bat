@echo off
REM Pureva Cosmetics - Professional Desktop App
REM Double-click this file to start the app.
cd /d "%~dp0"
title Pureva Cosmetics

REM Check if psycopg2 and Pillow are installed; install them if not.
python -c "import psycopg2, PIL" 2>nul
if %errorlevel%==0 goto runapp
py -c "import psycopg2, PIL" 2>nul
if %errorlevel%==0 goto runapp_py

echo Installing needed packages (psycopg2-binary, Pillow). Please wait...
python -m pip install -r requirements.txt
if %errorlevel% neq 0 (
    py -m pip install -r requirements.txt
)

:runapp
python main.py
if %errorlevel%==0 goto end
goto runapp_py_fallback

:runapp_py
py main.py
goto end

:runapp_py_fallback
py main.py

:end
pause
