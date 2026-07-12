# opencode-voice-whisper

Голосовой ввод для [opencode](https://opencode.ai) через локальный [Whisper](https://github.com/openai/whisper) (faster-whisper). Без облака, без API-ключей — всё работает на твоей машине.

Поддержка русского «из коробки». GPU CUDA опционально (на CPU тоже работает).

## Возможности

- Команда `/voice` в opencode TUI
- Локальное распознавание через faster-whisper (без OpenAI API)
- VAD с авто-остановкой по тишине (1.5 сек)
- Бипы-сигналы + Windows toast-уведомления
- GPU CUDA ускорение (опционально)
- Standalone-режим (запуск отдельно от opencode, копирует в буфер обмена)

## Требования

- **Windows 10/11** (тестировалось на Win10 22H2)
- **Python 3.10+** в PATH
- **opencode** 1.17.13+ (тестировалось на этой версии)
- **Микрофон** (любой)
- **GPU NVIDIA** опционально — на CPU работает медленнее, но работает

## Установка

### Автоматически (PowerShell)

```powershell
git clone https://github.com/<owner>/opencode-voice-whisper.git
cd opencode-voice-whisper
powershell -ExecutionPolicy Bypass -File install.ps1
```

### Вручную

1. Установи Python-зависимости:
   ```powershell
   pip install --user faster-whisper sounddevice numpy scipy
   pip install --user nvidia-cublas-cu12 nvidia-cudnn-cu12  # опционально, для GPU
   ```

2. Скопируй файлы в `~/.config/opencode/`:
   ```
   voice.py             -> ~/.config/opencode/voice/voice.py
   voice.cmd            -> ~/.config/opencode/voice/voice.cmd
   voice-standalone.cmd -> ~/.config/opencode/voice/voice-standalone.cmd
   voice.plugin.js      -> ~/.config/opencode/plugins/voice.js
   voice.command.md     -> ~/.config/opencode/commands/voice.md
   ```

3. Перезапусти opencode.

## Использование

### В opencode

Введи `/voice` и нажми Enter. После бипа говори 5-10 секунд. После 1.5 сек тишины запись остановится, и распознанный текст придёт в чат как твоё сообщение.

```
/voice
[бип] → говори → [бип] → помолчи → [бип]
```

### Standalone (без opencode)

Запусти `voice-standalone.cmd` — откроется окно с логом записи. После распознавания текст будет в буфере обмена, вставляй `Ctrl+V` куда угодно.

Можно повесить на хоткей: создай ярлык для `voice-standalone.cmd` → Свойства → **Быстрая клавиша** → нажми `Ctrl+Alt+V`.

## Конфигурация

Все параметры — флаги `voice.py`. Меняй их в `voice.md` (для команды `/voice`) или передавай при запуске standalone.

| Параметр | По умолчанию | Описание |
|---|---|---|
| `--model` | `small` | Модель Whisper: `tiny`, `base`, `small`, `medium`, `large-v3` |
| `--device` | `cuda` | `cuda` или `cpu` |
| `--compute-type` | `float16` | `float16` (GPU), `int8` (CPU) |
| `--language` | `ru` | Код языка |
| `--duration` | `0` | Фиксированная запись N сек (0 = авто VAD) |
| `--max-seconds` | `30` | Максимум секунд при VAD-записи |
| `--input-device` | `1` | Индекс микрофона (см. `--list-devices`) |

### Сменить модель на medium (лучше русский, медленнее)

В `~/.config/opencode/commands/voice.md`:
```markdown
---
description: Voice input via local Whisper (RU)
---
(voice)
```

И в `voice.cmd` поменяй строку запуска:
```bat
%PYTHON% "%SCRIPT%" --model medium %*
```

### Сменить микрофон

Узнай индекс нужного:
```powershell
python ~/.config/opencode/voice/voice.py --list-devices
```

Затем в `voice.cmd`:
```bat
%PYTHON% "%SCRIPT%" --input-device 17 %*
```

## Как это работает

```
/voice в opencode
   ↓
voice.md подставляет маркер "(voice)" как пользовательское сообщение
   ↓
Плагин voice.js ловит сообщение.part.updated с текстом "(voice)"
   ↓
Плагин запускает voice.cmd → voice.py
   ↓
voice.py:
  1. Бип 700 Гц (приготовься)
  2. Ждёт речь через микрофон (VAD)
  3. Бип 1000 Гц (поймал речь, пишет)
  4. Пишет пока есть сигнал, стоп через 1.5 сек тишины
  5. Бип 500 Гц (стоп)
  6. Whisper распознает (GPU CUDA ~2-5 сек / CPU ~10-30 сек)
  7. Toast + копирование в буфер
  8. Пишет текст в stdout
   ↓
Плагин берёт stdout и отправляет как новое сообщение пользователя
   ↓
LLM получает распознанный текст и отвечает
```

## Troubleshooting

### Не записывает с нужного микрофона

По умолчанию device=1 (HD Audio Mic). Если не тот:
```powershell
python ~/.config/opencode/voice/voice.py --list-devices
```
Ищешь устройство с наибольшим `rms` при записи, передаёшь его индекс через `--input-device N`.

### CUDA ошибка: cublas64_12.dll не найден

Поставь CUDA-библиотеки:
```powershell
pip install --user nvidia-cublas-cu12 nvidia-cudnn-cu12
```

### Кодировка сломалась (кракозябры)

Скрипт принудительно использует UTF-8. Если всё равно ломается:
- В PowerShell: `chcp 65001` перед запуском
- В voice.cmd уже стоит `chcp 65001 > nul`

### /voice не запускается

1. Проверь что opencode перезапущен после установки
2. Проверь лог: `~/.config/opencode/voice/voice-plugin.log`
3. В opencode 1.17.13 событие `tui.command.execute` не работает — плагин триггерится на `message.part.updated` с маркером "(voice)"

### Whisper галлюцинирует («это это это» на тишине)

Поставь модель побольше (`medium`) или подними порог VAD:
```python
energy_threshold=0.02  # в voice.py, функция record_vad
```

## Производительность

На Ryzen 5 2600 + GTX 1650 + small модель:

| Режим | 5 сек аудио |
|---|---|
| CPU int8 | 25-30 сек |
| GPU float16 | 2-5 сек |

GPU рекомендуется. small обычно достаточно для русского, medium — для лучшего качества.

## License

MIT

## Автор

Сделано с помощью opencode.
