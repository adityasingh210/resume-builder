@echo off
cd /d "%~dp0"
python -m pip install -q -r requirements.txt || goto :fail
python app.py
:fail
pause
