@echo off
title WhisperLabApp - Developer Mode
echo ===================================================
echo Starting WhisperLabApp in Developer Mode...
echo Console logs and output will be displayed below.
echo ===================================================
echo.
uv run python main.py
if errorlevel 1 (
    echo.
    echo Application exited with an error.
)
echo.
pause
