@echo off
cd /d "%~dp0"
if not exist ".venv-voix\Scripts\python.exe" (
  echo Installation requise. Voir VOIX.md.
  pause
  exit /b 1
)
".venv-voix\Scripts\python.exe" audition.py
if errorlevel 1 pause