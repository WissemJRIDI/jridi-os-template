# Reference

## MCP tools

JSON-RPC 2.0 over HTTP at `http://<BIND_ADDRESS>:<MCP_PORT>`
(default port `8788`), header `Authorization: Bearer <MCP_TOKEN>`.

| Tool | What it does |
|---|---|
| `screenshot` | Capture the desktop as an image |
| `mouse_move` | Move the pointer to x/y |
| `left_click` | Click at x/y, or at the current position if omitted |
| `type_text` | Type a string into the focused window |
| `key` | Press a key or chord (xdotool key syntax) |
| `run_shell` | Run a shell command inside the container |
| `desktop_resolution` | Set the desktop resolution (width x height) |

## Environment variables (`.env`)

| Variable | Default | Meaning |
|---|---|---|
| `BIND_ADDRESS` | `127.0.0.1` | Interface every port binds to; mesh/VPN address for remote access |
| `DESKTOP_USER` | `desktop` | Browser login user |
| `DESKTOP_PASSWORD` | — (required) | Browser login password |
| `DESKTOP_TITLE` | `JRIDI OS` | Desktop window title |
| `MCP_TOKEN` | — (required, 32+ chars) | Bearer token for the MCP server |
| `DESKTOP_HTTP_PORT` | `3000` | Host port for the desktop (HTTP) |
| `DESKTOP_HTTPS_PORT` | `3001` | Host port for the desktop (HTTPS, self-signed) |
| `MCP_PORT` | `8788` | MCP port (host and container) |
| `HOST_WORKSPACE_DIR` | `./workspace` | Host folder shared at `/mnt/workspace` |
| `PUID` / `PGID` | `1000` | Container user/group ids |
| `TZ` | `Etc/UTC` | Container timezone |

## Ports

| Port | Service | Exposure |
|---|---|---|
| 3000 | Desktop (KasmVNC HTTP) | `BIND_ADDRESS` only |
| 3001 | Desktop (KasmVNC HTTPS, self-signed) | `BIND_ADDRESS` only |
| 8788 | MCP server (JSON-RPC + bearer token) | `BIND_ADDRESS` only |

Never expose any of these to the public internet.
