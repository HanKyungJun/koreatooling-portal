@echo off
cd /d "%~dp0"
python generate.py >> wiki\reports\daily\generate.log 2>&1
