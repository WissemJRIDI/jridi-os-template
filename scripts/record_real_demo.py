#!/usr/bin/env python3
"""Record the README demo: a REAL capture, not an illustration.

Builds the MCP server with Bun, shows the fail-closed start without a
token, starts it with a dummy token against a headless Xvfb desktop,
then drives it over real JSON-RPC: initialize, tools/list, run_shell,
screenshot (the returned frame is shown), mouse_move/left_click/
type_text via xdotool, and a 401 for an unauthenticated request.

Run from the repo root. Needs: bun, curl, python3 + tkinter + Pillow,
scrot, xdotool, Xvfb, ffmpeg. The deployed desktop is Ubuntu/XFCE via
KasmVNC (see Dockerfile); this capture uses Xvfb with the same MCP
server and the same scrot/xdotool tooling the container installs.

    Xvfb :99 -screen 0 1280x720x24 &
    DISPLAY=:99 ffmpeg -f x11grab -video_size 1280x720 -framerate 10 \
        -i :99 -c:v libx264 -pix_fmt yuv420p docs/assets/demo.mp4 &
    DISPLAY=:99 python3 scripts/record_real_demo.py --srt docs/assets/demo.srt
    # then stop ffmpeg (Ctrl-C / SIGINT) and derive the GIF:
    ffmpeg -i docs/assets/demo.mp4 -vf "fps=7,scale=800:-1,split[a][b];\
[a]palettegen=max_colors=96[p];[b][p]paletteuse" docs/assets/demo.gif
"""
import json  # noqa: F401  (scene helpers)


import argparse
import os
import queue
import subprocess
import threading
import time
import tkinter as tk

BG, PANEL, INK, MUTED, ACCENT = "#101218", "#1a1e28", "#eef0f4", "#969eac", "#5ec962"
W, H = 1280, 720


class Recorder:
    def __init__(self, title: str, prompt: str):
        self.root = tk.Tk()
        self.root.overrideredirect(True)
        self.root.geometry(f"{W}x{H}+0+0")
        self.root.configure(bg=BG)
        self.prompt = prompt
        self.t0 = time.perf_counter()
        self.captions: list[tuple[float, str]] = []

        header = tk.Frame(self.root, bg=PANEL, height=44)
        header.pack(fill="x")
        tk.Label(header, text=title, bg=PANEL, fg=INK,
                 font=("DejaVu Sans", 15, "bold")).pack(side="left", padx=16, pady=8)
        tk.Label(header, text="● REC  real capture", bg=PANEL, fg="#e5534b",
                 font=("DejaVu Sans", 12, "bold")).pack(side="right", padx=16)

        body = tk.Frame(self.root, bg=BG)
        body.pack(fill="both", expand=True)
        self.term = tk.Text(body, bg=BG, fg=INK, insertbackground=INK,
                            font=("DejaVu Sans Mono", 12), wrap="word", width=100,
                            borderwidth=0, highlightthickness=0, padx=14, pady=10)
        self.term.pack(side="left", fill="both", expand=True)
        self.term.tag_configure("prompt", foreground=ACCENT)
        self.term.tag_configure("cmd", foreground=INK)
        self.term.tag_configure("out", foreground="#c9d1d9")
        self.term.tag_configure("note", foreground=MUTED)

        self.side = tk.Frame(body, bg=PANEL, width=560)
        self.side.pack_propagate(False)
        self.side_title = tk.Label(self.side, text="", bg=PANEL, fg=INK,
                                   font=("DejaVu Sans", 13, "bold"), wraplength=520)
        self.side_title.pack(pady=(10, 4))
        self.img_label = tk.Label(self.side, bg=PANEL)
        self.img_label.pack(padx=10)
        # Real desktop widgets the agent can click / type into (jridi-os demo).
        self.click_btn = tk.Button(
            self.side, text="Agent target: click me", font=("DejaVu Sans", 13),
            command=lambda: self.click_btn.configure(
                text="Clicked by the agent ✓", bg=ACCENT))
        self.entry = tk.Entry(self.side, font=("DejaVu Sans Mono", 13), width=42)
        self.entry.insert(0, "")
        self._photo = None

        cap = tk.Frame(self.root, bg="black", height=58)
        cap.pack(fill="x")
        cap.pack_propagate(False)
        self.caption_label = tk.Label(cap, text="", bg="black", fg="white",
                                      font=("DejaVu Sans", 16), wraplength=1240)
        self.caption_label.pack(expand=True)

        # Persistent bash so exports / background jobs survive between steps.
        env = {k: v for k, v in os.environ.items() if k != "MCP_TOKEN"}
        self.bash = subprocess.Popen(
            ["bash", "--norc"], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT, text=True, bufsize=1, env=env)
        self.lines: queue.Queue[str] = queue.Queue()
        threading.Thread(target=self._reader, daemon=True).start()
        self.root.update()

    def _reader(self):
        for line in self.bash.stdout:
            self.lines.put(line.rstrip("\n"))

    # -- UI helpers (called from worker thread via after) -------------------
    def _ui(self, fn):
        done = threading.Event()
        self.root.after(0, lambda: (fn(), done.set()))
        done.wait()

    def caption(self, text: str):
        self.captions.append((time.perf_counter() - self.t0, text))
        self._ui(lambda: self.caption_label.configure(text=text))

    def note(self, text: str):
        def f():
            self.term.insert("end", f"# {text}\n", "note")
            self.term.see("end")
        self._ui(f)

    def show_side(self, title: str, image_path: str | None = None,
                  widgets: bool = False):
        def f():
            if not self.side.winfo_ismapped():
                self.term.configure(width=62)
                self.side.pack(side="right", fill="y")
            self.side_title.configure(text=title)
            if image_path:
                from PIL import Image, ImageTk
                img = Image.open(image_path)
                img.thumbnail((535, 400))
                self._photo = ImageTk.PhotoImage(img)
                self.img_label.configure(image=self._photo)
            if widgets:
                self.click_btn.pack(pady=14)
                tk.Label(self.side, text="Text field (agent will type here):",
                         bg=PANEL, fg=MUTED, font=("DejaVu Sans", 12)).pack()
                self.entry.pack(pady=6)
            self.root.update()
        self._ui(f)
        time.sleep(0.3)

    def widget_center(self, which: str) -> tuple[int, int]:
        out = {}
        def f():
            w = self.click_btn if which == "button" else self.entry
            self.root.update()
            out["xy"] = (w.winfo_rootx() + w.winfo_width() // 2,
                         w.winfo_rooty() + w.winfo_height() // 2)
        self._ui(f)
        return out["xy"]

    # -- command execution ---------------------------------------------------
    def run(self, cmd: str, pace: float = 0.05, type_delay: float = 0.0035,
            settle: float = 0.3):
        def type_prompt():
            self.term.insert("end", f"{self.prompt} ", "prompt")
            self.term.see("end")
        self._ui(type_prompt)
        for ch in cmd:
            self._ui(lambda c=ch: (self.term.insert("end", c, "cmd"),
                                   self.term.see("end")))
            time.sleep(type_delay)
        self._ui(lambda: self.term.insert("end", "\n", "cmd"))
        time.sleep(0.25)
        marker = "__REC_DONE__"
        self.bash.stdin.write(f"{cmd}\necho {marker}\n")
        self.bash.stdin.flush()
        while True:
            line = self.lines.get()
            if line.strip() == marker:
                break
            self._ui(lambda l=line: (self.term.insert("end", l + "\n", "out"),
                                     self.term.see("end")))
            time.sleep(pace)
        time.sleep(settle)

    def pause(self, seconds: float):
        time.sleep(seconds)

    def finish(self, srt_path: str | None, hold: float = 1.8):
        time.sleep(hold)
        if srt_path:
            def ts(s: float) -> str:
                ms = int(round(s * 1000))
                return (f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:"
                        f"{ms // 1000 % 60:02d},{ms % 1000:03d}")
            end = time.perf_counter() - self.t0
            blocks = []
            for i, (start, text) in enumerate(self.captions):
                stop = self.captions[i + 1][0] if i + 1 < len(self.captions) else end
                blocks.append(f"{i + 1}\n{ts(start)} --> {ts(stop)}\n{text}\n")
            with open(srt_path, "w") as fh:
                fh.write("\n".join(blocks))
        self._ui(self.root.destroy)


def main_with(scene) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--srt", default=None)
    args = ap.parse_args()
    # Run the scene in a thread so Tk's mainloop owns the GUI thread.
    title, prompt, fn = scene()
    rec = Recorder(title, prompt)
    threading.Thread(target=lambda: fn(rec, args.srt), daemon=True).start()
    rec.root.mainloop()


def scene():
    def fn(rec: Recorder, srt):
        rec.caption("Real capture — building and driving the JRIDI OS MCP server on a headless Xvfb desktop (dummy token)")
        rec.pause(0.8)
        rec.run("bun build mcp/server.ts --target=bun --outfile /tmp/jridi-mcp.js && ls -lh /tmp/jridi-mcp.js")
        rec.caption("Fail-closed: without a long MCP_TOKEN the server refuses to start")
        rec.run('bun run mcp/server.ts; echo "exit=$?"')
        rec.caption("Start it with a dummy demo token (never do this with a real one on camera)")
        rec.run("export MCP_TOKEN=demo-token-0123456789abcdef0123456789 MCP_PORT=18788")
        rec.run("bun run mcp/server.ts > /tmp/mcp.log 2>&1 & sleep 1; cat /tmp/mcp.log")
        rec.run("""mcp() { curl -s -H "Authorization: Bearer $MCP_TOKEN" -d "$1" localhost:18788; echo; }""")
        rec.caption("MCP initialize handshake — real JSON-RPC over HTTP")
        rec.run("""mcp '{"jsonrpc":"2.0","id":1,"method":"initialize"}' | python3 -m json.tool""", pace=0.07)
        rec.caption("tools/list — the seven computer-use tools")
        rec.run("""mcp '{"jsonrpc":"2.0","id":2,"method":"tools/list"}' | grep -o '"name":"[^"]*"'""")
        rec.run("""txt() { python3 -c "import json,sys; print(json.load(sys.stdin)['result']['content'][0]['text'])"; }""")
        rec.caption("tools/call run_shell — a real shell inside the desktop session")
        rec.run("""mcp '{"jsonrpc":"2.0","id":3,"method":"tools/call","params":{"name":"run_shell","arguments":{"command":"echo hello from inside the desktop; uname -sr"}}}' | txt""")
        rec.caption("tools/call screenshot — capturing this very desktop via scrot")
        rec.run("""mcp '{"jsonrpc":"2.0","id":4,"method":"tools/call","params":{"name":"screenshot","arguments":{}}}' | python3 -c "import json,sys,base64; d=json.load(sys.stdin)['result']['content'][0]['data']; open('/tmp/desktop.png','wb').write(base64.b64decode(d)); print('saved /tmp/desktop.png')" && ls -lh /tmp/desktop.png""", pace=0.07)
        rec.show_side("Returned by the screenshot tool (actual frame)", "/tmp/desktop.png", widgets=True)
        rec.caption("That image is the screenshot the tool just returned — now mouse + keyboard")
        rec.pause(1.0)
        bx, by = rec.widget_center("button")
        ex, ey = rec.widget_center("entry")
        rec.run(f"""mcp '{{"jsonrpc":"2.0","id":5,"method":"tools/call","params":{{"name":"mouse_move","arguments":{{"x":{bx},"y":{by}}}}}}}' | txt""")
        rec.caption("left_click on the button, then click the text field and type into it")
        rec.run(f"""mcp '{{"jsonrpc":"2.0","id":6,"method":"tools/call","params":{{"name":"left_click","arguments":{{"x":{bx},"y":{by}}}}}}}' | txt""")
        rec.run(f"""mcp '{{"jsonrpc":"2.0","id":7,"method":"tools/call","params":{{"name":"left_click","arguments":{{"x":{ex},"y":{ey}}}}}}}' | txt""")
        rec.run("""mcp '{"jsonrpc":"2.0","id":8,"method":"tools/call","params":{"name":"type_text","arguments":{"text":"typed by the agent via xdotool"}}}' | txt""")
        rec.pause(0.9)
        rec.caption("No token, no access: unauthenticated requests get 401")
        rec.run("""curl -s -o /dev/null -w 'HTTP %{http_code}\\n' -d '{}' localhost:18788""")
        rec.run("kill %1; echo 'MCP server stopped'")
        rec.caption("JRIDI OS — self-hosted agentic desktop + computer-use MCP. Loopback / private mesh only.")
        rec.finish(srt)
    return ("JRIDI OS — MCP server, live", "jridi-os-template $", fn)


if __name__ == "__main__":
    main_with(scene)
