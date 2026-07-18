@echo off
REM Wrapper for voice.py - invoked by the opencode-voice-whisper plugin
REM Runs local Whisper (GPU CUDA, if available) for recording + transcription

REM UTF-8 for correct Cyrillic in stdout (critical on Windows)
chcp 65001 > nul

REM Whisper configures PATH for CUDA DLLs itself via importlib in voice.py,
REM but we also expose the variables for stability.
set "PYTHONIOENCODING=utf-8"
set "PYTHONUTF8=1"

set "PYTHON=py -3.10"
set "SCRIPT=%USERPROFILE%\.config\opencode\voice\voice.py"

if not exist "%SCRIPT%" (
  echo [voice] Script not found: %SCRIPT% 1>&2
  exit /b 1
)

if defined OPENCODE_VOICE_DEBUG echo [voice.cmd] %PYTHON% %SCRIPT% %* 1>&2

%PYTHON% "%SCRIPT%" %*
