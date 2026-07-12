#!/usr/bin/env python3
"""
voice.py - Локальный голосовой ввод через faster-whisper.

Режимы:
  python voice.py                    # авто-запись с VAD (по умолчанию)
  python voice.py --duration 6       # фиксированная запись 6 сек
  python voice.py --file audio.wav   # распознать существующий файл

Вывод: только распознанный текст в stdout (всё остальное в stderr).
"""
import argparse
import sys
import time
import subprocess
import os
import numpy as np
import sounddevice as sd

# Принудительный UTF-8 на stdout (для корректной кириллицы под Windows)
try:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
except Exception:
    pass

# Найти и добавить CUDA DLLs (cublas/cudnn) в PATH для GPU-режима.
# DLLs ставятся через `pip install --user nvidia-cublas-cu12 nvidia-cudnn-cu12`
# и лежат в site-packages/nvidia/*/bin/. Ищем site-packages автоматически.
def _add_cuda_to_path() -> None:
    try:
        import importlib.util
        site_spec = importlib.util.find_spec("nvidia")
        if site_spec is None or not site_spec.submodule_search_locations:
            return
        nvidia_root = list(site_spec.submodule_search_locations)[0]
        for sub in ("cublas", "cudnn", "cuda_nvrtc"):
            p = os.path.join(nvidia_root, sub, "bin")
            if os.path.isdir(p):
                os.environ["PATH"] = p + os.pathsep + os.environ.get("PATH", "")
    except Exception:
        pass


_add_cuda_to_path()

try:
    import winsound
    def beep(freq: int, ms: int) -> None:
        try:
            winsound.Beep(freq, ms)
        except Exception:
            pass
except ImportError:
    def beep(freq: int, ms: int) -> None:
        pass


def log(msg: str) -> None:
    print(msg, file=sys.stderr, flush=True)


def auto_pick_device(preferred_hostapi: str = "WASAPI") -> int:
    """Подобрать рабочее устройство ввода: record 0.5s, выбрать с макс RMS."""
    best_idx, best_rms = -1, 0.0
    devices = sd.query_devices()
    for i, d in enumerate(devices):
        if d["max_input_channels"] < 1:
            continue
        hostapi = sd.query_hostapis(d["hostapi"])["name"]
        # На Windows предпочитаем WASAPI / MME (не Microsoft Sound Mapper)
        try:
            sr = int(d["default_samplerate"])
            rec = sd.rec(int(0.5 * sr), samplerate=sr, channels=1,
                         dtype="float32", device=i)
            sd.wait()
            rms = float(np.sqrt(np.mean(rec ** 2)))
            if rms > best_rms:
                best_idx, best_rms = i, rms
        except Exception:
            pass
    log(f"[*] Auto-picked device #{best_idx} (rms={best_rms:.4f})")
    return best_idx


def toast(title: str, body: str, timeout_ms: int = 6000) -> None:
    """Windows 10/11 toast через PowerShell (без сторонних зависимостей)."""
    ps = (
        "[Windows.UI.Notifications.ToastNotificationManager, Windows.UI.Notifications, "
        "ContentType = WindowsRuntime] | Out-Null; "
        "$template = [Windows.UI.Notifications.ToastNotificationManager]::GetTemplateContent("
        "[Windows.UI.Notifications.ToastTemplateType]::ToastText02); "
        "$text = $template.GetElementsByTagName('text'); "
        f"$text.Item(0).AppendChild($template.CreateTextNode('{title}')) | Out-Null; "
        f"$text.Item(1).AppendChild($template.CreateTextNode('{body}')) | Out-Null; "
        "$toast = [Windows.UI.Notifications.ToastNotification]::new($template); "
        "[Windows.UI.Notifications.ToastNotificationManager]::CreateToastNotifier('Voice').Show($toast)"
    )
    try:
        subprocess.run(
            ["powershell", "-NoProfile", "-Command", ps],
            capture_output=True, timeout=5,
        )
    except Exception:
        pass


def copy_to_clipboard(text: str) -> None:
    """Копирование в буфер обмена через clip.exe."""
    try:
        proc = subprocess.Popen(["clip"], stdin=subprocess.PIPE)
        proc.communicate(input=text.encode("utf-16le"))
    except Exception:
        pass


def record_fixed(duration: float, samplerate: int = 16000,
                 device: int = None) -> np.ndarray:
    log(f"[*] Recording {duration}s ...")
    audio = sd.rec(int(duration * samplerate), samplerate=samplerate,
                   channels=1, dtype="float32", device=device)
    sd.wait()
    return audio.flatten()


def record_vad(samplerate: int = 16000,
               max_seconds: float = 30.0,
               silence_seconds: float = 1.5,
               energy_threshold: float = 0.012,
               pre_roll: float = 0.3,
               device: int = None) -> np.ndarray:
    """
    Запись с авто-остановкой по тишине:
      1) ждём когда громкость превысит порог (началась речь)
      2) пишем пока громкость выше порога
      3) после silence_seconds тишины - останавливаемся
      4) максимум max_seconds
    pre_roll - буфер до срабатывания, чтобы не обрезать первое слово
    """
    block = int(samplerate * 0.1)  # 100ms блоки
    pre_roll_blocks = max(1, int(pre_roll / 0.1))

    audio_chunks = []
    pre_buffer = []
    started = False
    silent_blocks = 0
    total_blocks = 0
    max_blocks = int(max_seconds / 0.1)
    silence_target = int(silence_seconds / 0.1)

    # Короткий сигнал: "приготовься говорить"
    beep(700, 100)
    toast("Voice", "Слушаю микрофон... говори")

    log("[*] Слушаю микрофон... (молчи и начни говорить)")

    with sd.InputStream(samplerate=samplerate, channels=1,
                        blocksize=block, dtype="float32", device=device) as stream:
        while total_blocks < max_blocks:
            chunk, _ = stream.read(block)
            chunk = chunk.flatten()
            rms = float(np.sqrt(np.mean(chunk ** 2)))

            if not started:
                pre_buffer.append(chunk)
                if len(pre_buffer) > pre_roll_blocks:
                    pre_buffer.pop(0)
                if rms > energy_threshold:
                    started = True
                    for b in pre_buffer:
                        audio_chunks.append(b)
                    log("[*] Поймал речь, пишу...")
                    beep(1000, 80)
            else:
                audio_chunks.append(chunk)
                if rms < energy_threshold:
                    silent_blocks += 1
                    if silent_blocks >= silence_target:
                        log(f"[*] Тишина {silence_seconds}s - стоп")
                        beep(500, 120)
                        break
                else:
                    silent_blocks = 0
            total_blocks += 1

    if not audio_chunks:
        return np.array([], dtype="float32")
    return np.concatenate(audio_chunks, axis=0).flatten()


def transcribe(audio_or_path, model_size: str, device: str,
               compute_type: str, language: str) -> str:
    from faster_whisper import WhisperModel
    log(f"[*] Loading model '{model_size}' on {device} ({compute_type})...")
    t0 = time.time()
    model = WhisperModel(model_size, device=device, compute_type=compute_type)
    log(f"[*] Model loaded in {time.time()-t0:.1f}s")

    t0 = time.time()
    segments, _info = model.transcribe(
        audio_or_path, language=language, beam_size=5,
        vad_filter=True,
        vad_parameters=dict(min_silence_duration_ms=500),
    )
    text = " ".join(seg.text.strip() for seg in segments).strip()
    log(f"[*] Transcribed in {time.time()-t0:.1f}s")
    return text


def main():
    p = argparse.ArgumentParser(description="Voice -> text via faster-whisper")
    p.add_argument("--model", default="small",
                   help="Модель: tiny, base, small, medium, large-v3 (по умолч. small)")
    p.add_argument("--device", default="cuda",
                   help="cuda или cpu (по умолч. cuda)")
    p.add_argument("--compute-type", default="float16",
                   help="float16 (GPU), int8 (CPU)")
    p.add_argument("--language", default="ru")
    p.add_argument("--duration", type=float, default=0,
                   help="Фиксированная запись N сек (0 = авто VAD)")
    p.add_argument("--file", help="Распознать существующий файл")
    p.add_argument("--max-seconds", type=float, default=30.0)
    p.add_argument("--list-devices", action="store_true",
                   help="Показать список устройств ввода и выйти")
    p.add_argument("--input-device", type=int, default=1,
                   help="Индекс устройства ввода (из --list-devices). По умолчанию 1.")
    p.add_argument("--dry-run", action="store_true",
                   help="Без записи: вывести тестовый текст (для проверки интеграции)")
    args = p.parse_args()

    if args.list_devices:
        print(sd.query_devices())
        return

    if args.dry_run:
        text = "тест распознавания голоса 1 2 3"
        sys.stdout.write(text)
        sys.stdout.flush()
        return

    # Устройство ввода (по умолчанию 1 = HD Audio Mic, проверено)
    device = args.input_device

    # Корректировка compute_type под CPU
    if args.device == "cpu" and args.compute_type == "float16":
        args.compute_type = "int8"

    if args.file:
        text = transcribe(args.file, args.model, args.device,
                          args.compute_type, args.language)
    else:
        if args.duration > 0:
            audio = record_fixed(args.duration, device=device)
        else:
            audio = record_vad(max_seconds=args.max_seconds, device=device)

        if len(audio) == 0:
            log("[!] Нет звука")
            toast("Voice", "Нет звука")
            return
        log(f"[*] Аудио: {len(audio)/16000:.1f}s")
        text = transcribe(audio, args.model, args.device,
                          args.compute_type, args.language)

    # Показать транскрипт в Windows-уведомлении
    preview = text if len(text) <= 200 else text[:200] + "..."
    toast("Voice готов:", preview if preview else "(пусто)")
    # Дублируем в буфер обмена (на случай если из /voice не вставилось)
    copy_to_clipboard(text)

    # Только текст в stdout
    sys.stdout.write(text)
    sys.stdout.flush()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        log("\n[!] Прервано")
        sys.exit(130)
    except Exception as e:
        log(f"[!] Ошибка: {e}")
        import traceback
        traceback.print_exc(file=sys.stderr)
        sys.exit(1)
