# install.ps1 - установка opencode-voice-whisper
# Запускать из корня репозитория:
#   powershell -ExecutionPolicy Bypass -File install.ps1

$ErrorActionPreference = "Stop"

$RepoDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$OpencodeDir = Join-Path $env:USERPROFILE ".config\opencode"
$VoiceDir = Join-Path $OpencodeDir "voice"
$PluginsDir = Join-Path $OpencodeDir "plugins"
$CommandsDir = Join-Path $OpencodeDir "commands"

Write-Host "=== opencode-voice-whisper installer ===" -ForegroundColor Cyan
Write-Host "Repo:    $RepoDir"
Write-Host "Install: $OpencodeDir"
Write-Host ""

# 1. Проверяем Python
Write-Host "[1/6] Проверяю Python... " -NoNewline
try {
    $pyVersion = (python --version 2>&1) -replace "^Python ", ""
    if ($LASTEXITCODE -ne 0) { throw "no python" }
    Write-Host "OK ($pyVersion)" -ForegroundColor Green
} catch {
    Write-Host "НЕ НАЙДЕН" -ForegroundColor Red
    Write-Host "Установи Python 3.10+ с https://python.org и запусти снова."
    exit 1
}

# 2. Проверяем opencode
Write-Host "[2/6] Проверяю opencode... " -NoNewline
$oc = Get-Command opencode -ErrorAction SilentlyContinue
if ($oc) {
    Write-Host "OK ($($oc.Source))" -ForegroundColor Green
} else {
    Write-Host "НЕ НАЙДЕН" -ForegroundColor Yellow
    Write-Host "Установи opencode: https://opencode.ai/docs/"
    Write-Host "Продолжаю установку файлов - плагин подхватится позже."
}

# 3. Создаём папки
Write-Host "[3/6] Создаю папки... " -NoNewline
New-Item -ItemType Directory -Path $VoiceDir -Force | Out-Null
New-Item -ItemType Directory -Path $PluginsDir -Force | Out-Null
New-Item -ItemType Directory -Path $CommandsDir -Force | Out-Null
Write-Host "OK" -ForegroundColor Green

# 4. Копируем файлы плагина
Write-Host "[4/6] Копирую файлы... " -NoNewline
Copy-Item (Join-Path $RepoDir "voice.py")             (Join-Path $VoiceDir "voice.py") -Force
Copy-Item (Join-Path $RepoDir "voice.cmd")            (Join-Path $VoiceDir "voice.cmd") -Force
Copy-Item (Join-Path $RepoDir "voice-standalone.cmd") (Join-Path $VoiceDir "voice-standalone.cmd") -Force
Copy-Item (Join-Path $RepoDir "voice.plugin.js")      (Join-Path $PluginsDir "voice.js") -Force
Copy-Item (Join-Path $RepoDir "voice.command.md")     (Join-Path $CommandsDir "voice.md") -Force
Write-Host "OK" -ForegroundColor Green

# 5. Устанавливаем Python-зависимости
Write-Host "[5/6] Python-зависимости (faster-whisper, sounddevice)... " -NoNewline
try {
    pip install --user --upgrade faster-whisper sounddevice numpy scipy 2>&1 | Out-Null
    Write-Host "OK" -ForegroundColor Green
} catch {
    Write-Host "ОШИБКА" -ForegroundColor Red
    Write-Host "Поставь вручную: pip install --user faster-whisper sounddevice numpy scipy"
}

# 6. CUDA (опционально, для GPU)
Write-Host "[6/6] CUDA libs для GPU (опционально)... " -NoNewline
try {
    pip install --user nvidia-cublas-cu12 nvidia-cudnn-cu12 2>&1 | Out-Null
    Write-Host "OK" -ForegroundColor Green
} catch {
    Write-Host "ОШИБКА (можно пропустить, будет CPU)" -ForegroundColor Yellow
}

Write-Host ""
Write-Host "=== Установка завершена ===" -ForegroundColor Green
Write-Host ""
Write-Host "Что дальше:"
Write-Host "  1. Перезапусти opencode"
Write-Host "  2. Введи /voice - услышишь бип, говори по-русски"
Write-Host "  3. После 1.5 сек тишины текст придёт в чат"
Write-Host ""
Write-Host "Если работает на CPU медленно - поставь модель tiny или base:"
Write-Host "  python `"$VoiceDir\voice.py`" --model tiny --dry-run"
Write-Host ""
Write-Host "Standalone режим (без opencode):"
Write-Host "  Запусти: $VoiceDir\voice-standalone.cmd"
