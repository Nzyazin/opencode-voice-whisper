@echo off
REM Wrapper for voice.py - вызывается плагином opencode-voice-whisper
REM Запускает локальный Whisper (GPU CUDA, если есть) на запись + распознавание

REM UTF-8 для корректной кириллицы в stdout (критично под Windows)
chcp 65001 > nul

REM Whisper сам настраивает PATH для CUDA DLLs через importlib в voice.py,
REM но мы также прокинем переменные для стабильности.
set "PYTHONIOENCODING=utf-8"
set "PYTHONUTF8=1"

set "PYTHON=python"
set "SCRIPT=%USERPROFILE%\.config\opencode\voice\voice.py"

if not exist "%SCRIPT%" (
  echo [voice] Script not found: %SCRIPT% 1>&2
  exit /b 1
)

if defined OPENCODE_VOICE_DEBUG echo [voice.cmd] %PYTHON% %SCRIPT% %* 1>&2

%PYTHON% "%SCRIPT%" %*
