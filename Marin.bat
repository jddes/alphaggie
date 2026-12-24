@echo off
cd /d "%~dp0"
".venv-voix\Scripts\python.exe" -u marin.py %*
if errorlevel 1 pause