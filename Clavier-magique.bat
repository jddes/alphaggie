@echo off
cd /d "%~dp0"
python jeu.py --mode libre
if errorlevel 1 pause