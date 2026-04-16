@echo off
chcp 65001 >nul
cd /d "%~dp0"
set PYTHONPATH=%~dp0Lib\site-packages
python.exe main.py %*
