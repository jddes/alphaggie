@echo off
cd /d "%~dp0"
python jeu.py --mode alternance
if errorlevel 1 pause