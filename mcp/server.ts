// JRIDI OS computer-use MCP server — lets an AI client drive the desktop:
// screenshot, mouse, keyboard, shell. JSON-RPC 2.0 over HTTP, Bearer token auth.
// Runs inside the desktop container against DISPLAY=:1 (KasmVNC).

const PORT = Number(process.env.MCP_PORT ?? 8788);
const TOKEN = process.env.MCP_TOKEN ?? "";
// Fail closed: this server can run arbitrary shell commands in the desktop.
// Refuse to start without a long token instead of serving unauthenticated.
if (TOKEN.length < 32) {
  console.error("MCP_TOKEN is missing or shorter than 32 characters; refusing to start.");
  process.exit(1);
}
function tokenOk(header: string | null): boolean {
  const expected = `Bearer ${TOKEN}`;
  if (!header || header.length !== expected.length) return false;
  let diff = 0;
  for (let i = 0; i < expected.length; i++) diff |= header.charCodeAt(i) ^ expected.charCodeAt(i);
  return diff === 0;
}
const DISPLAY = process.env.DISPLAY ?? ":1";

async function sh(cmd: string): Promise<{ out: string; code: number }> {
  const p = Bun.spawn(["bash", "-lc", cmd], {
    env: { ...process.env, DISPLAY },
    stdout: "pipe",
    stderr: "pipe",
  });
  const out = await new Response(p.stdout).text();
  const err = await new Response(p.stderr).text();
  const code = await p.exited;
  return { out: out + (err ? `\n[stderr] ${err}` : ""), code };
}

const tools = [
  {
    name: "screenshot",
    description: "Capture the desktop as a PNG image",
    inputSchema: { type: "object", properties: {} },
  },
  {
    name: "mouse_move",
    description: "Move the mouse pointer to x,y",
    inputSchema: {
      type: "object",
      properties: { x: { type: "number" }, y: { type: "number" } },
      required: ["x", "y"],
    },
  },
  {
    name: "left_click",
    description: "Left-click at x,y (or current position if omitted)",
    inputSchema: {
      type: "object",
      properties: { x: { type: "number" }, y: { type: "number" } },
    },
  },
  {
    name: "type_text",
    description: "Type text into the focused window",
    inputSchema: {
      type: "object",
      properties: { text: { type: "string" } },
      required: ["text"],
    },
  },
  {
    name: "key",
    description: "Press a key or chord, xdotool syntax (e.g. Return, ctrl+l, alt+Tab)",
    inputSchema: {
      type: "object",
      properties: { keys: { type: "string" } },
      required: ["keys"],
    },
  },
  {
    name: "run_shell",
    description: "Run a shell command inside the desktop and return its output",
    inputSchema: {
      type: "object",
      properties: { command: { type: "string" } },
      required: ["command"],
    },
  },
  {
    name: "desktop_resolution",
    description: "Set desktop resolution, e.g. 2560x1440",
    inputSchema: {
      type: "object",
      properties: { width: { type: "number" }, height: { type: "number" } },
      required: ["width", "height"],
    },
  },
];

async function callTool(name: string, args: any): Promise<any> {
  switch (name) {
    case "screenshot": {
      const file = `/tmp/jridi-shot-${Date.now()}.png`;
      const r = await sh(`scrot -o ${file} && base64 -w0 ${file} && rm ${file}`);
      if (r.code !== 0) throw new Error(`screenshot failed: ${r.out}`);
      return { content: [{ type: "image", data: r.out.trim(), mimeType: "image/png" }] };
    }
    case "mouse_move":
      await sh(`xdotool mousemove ${args.x} ${args.y}`);
      break;
    case "left_click":
      await sh(
        args.x !== undefined
          ? `xdotool mousemove ${args.x} ${args.y} click 1`
          : `xdotool click 1`,
      );
      break;
    case "type_text": {
      const p = Bun.spawn(["xdotool", "type", "--delay", "12", "--", args.text], {
        env: { ...process.env, DISPLAY },
      });
      await p.exited;
      break;
    }
    case "key":
      await sh(`xdotool key ${args.keys}`);
      break;
    case "run_shell": {
      const r = await sh(args.command);
      return { content: [{ type: "text", text: `[exit ${r.code}]\n${r.out}` }] };
    }
    case "desktop_resolution": {
      const r = await sh(
        `xrandr --output $(xrandr | awk '/ connected/{print $1; exit}') --mode ${args.width}x${args.height}`,
      );
      return { content: [{ type: "text", text: r.out || "ok" }] };
    }
    default:
      throw new Error(`unknown tool: ${name}`);
  }
  return { content: [{ type: "text", text: "ok" }] };
}

Bun.serve({
  port: PORT,
  async fetch(req) {
    if (!tokenOk(req.headers.get("authorization"))) {
      return new Response("unauthorized", { status: 401 });
    }
    if (req.method !== "POST") return new Response("JRIDI OS MCP", { status: 200 });
    const msg = await req.json().catch(() => null);
    if (!msg) return Response.json({ jsonrpc: "2.0", id: null, error: { code: -32700, message: "parse error" } });
    const reply = (result: any) => Response.json({ jsonrpc: "2.0", id: msg.id ?? null, result });
    try {
      switch (msg.method) {
        case "initialize":
          return reply({
            protocolVersion: "2025-03-26",
            capabilities: { tools: {} },
            serverInfo: { name: "jridi-os-computeruse", version: "0.1.0" },
          });
        case "notifications/initialized":
          return new Response(null, { status: 202 });
        case "tools/list":
          return reply({ tools });
        case "tools/call":
          return reply(await callTool(msg.params.name, msg.params.arguments ?? {}));
        default:
          return Response.json({
            jsonrpc: "2.0",
            id: msg.id ?? null,
            error: { code: -32601, message: `method not found: ${msg.method}` },
          });
      }
    } catch (e: any) {
      return reply({ content: [{ type: "text", text: `error: ${e.message}` }], isError: true });
    }
  },
});

console.log(`JRIDI OS MCP listening on :${PORT} (display ${DISPLAY})`);
