@echo off
cd /d "%~dp0"
python jeu.py --mode cherche
if errorlevel 1 pause