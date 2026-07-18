@echo off
REM Standalone voice recorder - opens a VISIBLE window with the process log.
REM Can be run independently of opencode, bound to a hotkey, etc.
REM Result is copied to the clipboard, then paste via Ctrl+V anywhere.

title Voice input (Whisper)
mode con: cols=80 lines=12
color 0A
chcp 65001 > nul

echo ============================================================
echo   VOICE INPUT (Whisper)
echo ============================================================
echo.
echo  Speak right after the beep. Stay silent for 1.5 sec to stop.
echo  Max - 30 sec.
echo.
echo ------------------------------------------------------------

set "PYTHONIOENCODING=utf-8"
set "PYTHONUTF8=1"
py -3.10 "%USERPROFILE%\.config\opencode\voice\voice.py" %*

echo.
echo ------------------------------------------------------------
echo  Text recognized and copied to clipboard.
echo  Press Ctrl+V to paste (into opencode, browser, anywhere).
echo ------------------------------------------------------------
pause
