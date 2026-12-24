@echo off
cd /d "%~dp0"
python jeu.py
if errorlevel 1 pause
