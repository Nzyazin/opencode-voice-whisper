// Voice input plugin for opencode
// Триггерится на сообщение "(voice)" (шаблон команды /voice).
// Запускает запись + Whisper, отправляет распознанный текст как новое сообщение.
// Репозиторий: https://github.com/<owner>/opencode-voice-whisper

import { execFile } from "node:child_process"
import { promisify } from "node:util"
import { homedir } from "node:os"
import { existsSync } from "node:fs"

const execFileAsync = promisify(execFile)

const VOICE_CMD_WIN = `${homedir()}\\.config\\opencode\\voice\\voice.cmd`
const VOICE_CMD_UNIX = `${homedir()}/.config/opencode/voice/voice.sh`

const MARKER = "(voice)"

async function runVoice() {
  if (process.platform === "win32") {
    const { stdout } = await execFileAsync("cmd", ["/c", VOICE_CMD_WIN], {
      maxBuffer: 10 * 1024 * 1024,
      encoding: "utf8",
    })
    return stdout
  }
  const { stdout } = await execFileAsync("sh", [VOICE_CMD_UNIX], {
    maxBuffer: 10 * 1024 * 1024,
    encoding: "utf8",
  })
  return stdout
}

export const VoicePlugin = async ({ client }) => {
  let busy = false

  return {
    event: async ({ event }) => {
      if (busy) return
      if (event.type !== "message.part.updated") return

      const part = event.properties?.part
      if (!part || part.type !== "text") return
      if ((part.text || "").trim() !== MARKER) return

      const sessionId = event.properties.sessionID
      busy = true

      try {
        await client.tui.showToast({
          body: { message: "Voice: слушаю микрофон...", variant: "info" },
        })

        const text = (await runVoice()).trim()

        if (text) {
          await client.session.prompt({
            path: { id: sessionId },
            body: { parts: [{ type: "text", text }] },
          })
          await client.tui.showToast({
            body: {
              message: `Распознано: ${
                text.length > 60 ? text.slice(0, 60) + "..." : text
              }`,
              variant: "success",
            },
          })
        } else {
          await client.tui.showToast({
            body: { message: "Voice: ничего не распознано", variant: "error" },
          })
        }
      } catch (err) {
        console.error("[voice plugin]", err)
        await client.tui.showToast({
          body: { message: `Voice error: ${err.message || err}`, variant: "error" },
        })
      } finally {
        busy = false
      }
    },
  }
}
