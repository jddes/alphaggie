@echo off
cd /d "%~dp0"
python editeur.py
if errorlevel 1 pause