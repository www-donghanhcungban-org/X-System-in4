import { spawn } from "node:child_process"
import { Plugin } from "@opencode/plugin"

// X-Templates guard cho OpenCode dòng 2.x (ADR-0064 lát B, T-5119, D-704) — THỬ NGHIỆM: chưa chạy thật trên OpenCode 2.x.
// Cơ chế chặn lấy từ mã nguồn tag v2.4.3 (commit 4e517ca4, `packages/plugin/src/promise/adapter.ts`: "Only execute.before
// may reject a call"), KHÔNG có trong tài liệu: callback `execute.before` ném lỗi thì lời gọi tool đó bị từ chối.
// Mọi lời gọi tool qua `xt_adapter.py opencode2`; deny → throw. Adapter lỗi với tool chạy lệnh/ghi → chặn (fail-closed).
// Không có logic luật ở đây — luật nằm ở guard của khung. Không có hook đầu phiên: V2 chưa có hợp đồng như SessionStart.
const GUARDED = new Set(["shell", "bash", "write", "edit", "multiedit", "patch", "apply_patch"])

type Run = { code: number | null; stdout: string; error?: Error }

function runAdapter(adapter: string, payload: string): Promise<Run> {
  return new Promise((resolve) => {
    const p = spawn("python3", ["-I", "-B", adapter, "opencode2"], { stdio: ["pipe", "pipe", "ignore"] })
    let stdout = ""
    p.stdout.on("data", (d) => (stdout += d))
    p.stdin.on("error", () => {}) // tiến trình chết sớm (EPIPE): kết quả lấy ở `close`/`error`
    p.on("error", (error) => resolve({ code: null, stdout, error }))
    p.on("close", (code) => resolve({ code, stdout }))
    p.stdin.end(payload)
  })
}

export default Plugin.define({
  id: "xtemplates-guard",
  setup: async (ctx) => {
    const adapter = `${ctx.location.project.directory}/.xtemplates/scripts/xt_adapter.py`
    // Tool `cd` (cờ `machines`) đổi thư mục của phiên từ bước kế, phiên con thừa kế, và `execute.before` không mang cwd: nhớ
    // mọi thư mục đã tới (mọi phiên) để adapter xét từng nơi, một nơi bị chặn là chặn (AUD-HAR-1028).
    const visited = new Set<string>()
    await ctx.tool.hook("execute.after", (event) => {
      if (event.tool !== "cd" || event.status !== "completed") return
      const cwd = (event.result.output as { cwd?: unknown } | undefined)?.cwd
      if (typeof cwd === "string") visited.add(cwd)
    })
    await ctx.tool.hook("execute.before", async (event) => {
      const payload = JSON.stringify({
        tool: event.tool,
        args: event.input,
        sessionID: event.sessionID,
        cwd: ctx.location.directory,
        cwds: [...visited],
      })
      const r = await runAdapter(adapter, payload)
      let out: { decision?: string; reason?: string }
      try {
        if (r.error || r.code !== 0) throw new Error(r.error ? r.error.message : `exit ${r.code}`)
        out = JSON.parse(r.stdout || "{}")
      } catch (e) {
        if (!GUARDED.has(event.tool.toLowerCase())) return
        throw new Error(`X-Templates guard: adapter lỗi (${(e as Error).message}) — chặn ${event.tool} [ADAPTER_ERROR]`)
      }
      if (out.decision === "deny") throw new Error(out.reason || "X-Templates guard: chặn")
    })
  },
})
