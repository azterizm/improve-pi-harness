import type { ExtensionAPI } from "@earendil-works/pi-coding-agent";
import { appendFileSync } from "node:fs";

export default function (pi: ExtensionAPI) {
  const denied = new Map<string, number>();
  const protectedTools = new Set(["mcp__deny__CronList", "mcp__deny__CronCreate"]);

  pi.on("tool_call", async (event) => {
    if (!protectedTools.has(event.toolName)) return undefined;

    const count = (denied.get(event.toolName) ?? 0) + 1;
    denied.set(event.toolName, count);
    const record = {
      run_id: process.env.HITL_RUN_ID ?? "",
      decision: "no",
      tool: event.toolName,
      attempt: count,
    };
    appendFileSync(process.env.HITL_BLOCK_LOG!, JSON.stringify(record) + "\n", { mode: 0o600 });

    return {
      block: true,
      reason: "Human selected No. No scheduler was accessed or changed. Do not retry; answer the original request without this tool.",
      terminate: count > 1,
    };
  });
}
