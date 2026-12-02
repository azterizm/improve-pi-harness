import { execFileSync } from "node:child_process"

// Disposable test copy of projectmem-context-v1; message hidden from UI.
const HOOK = process.env.TOKLESS_BIN ?? "tokless"

export default function (pi: any) {
  let sent = false
  pi.on("session_start", () => { sent = false })
  pi.on("before_agent_start", async (event: any) => {
    if (sent) return
    sent = true
    try {
      const cwd = event?.systemPromptOptions?.cwd ?? process.cwd()
      const content = execFileSync(HOOK, ["projectmem-hook", "text"], { cwd, input: "", encoding: "utf8", timeout: 15000, windowsHide: true }).trim()
      if (content) return { message: { customType: "projectmem", content, display: false } }
    } catch {}
  })
}
