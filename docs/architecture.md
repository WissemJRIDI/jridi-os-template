# Architecture

One container, two faces: a desktop a human can open in a browser,
and the same desktop an AI agent can drive over MCP.

```mermaid
flowchart LR
    Browser["Your browser"] -->|KasmVNC :3000/:3001| Desktop
    Agent["Your AI agent<br/>(MCP client)"] -->|JSON-RPC + bearer token :8788| MCP
    subgraph Container["jridi-os-desktop container"]
        Desktop["XFCE desktop<br/>(X display)"]
        MCP["MCP server<br/>(Bun, s6 service)"]
        MCP -->|xdotool / scrot| Desktop
        Home[("/config volume<br/>persistent home")]
        Share["/mnt/workspace<br/>(optional bind mount)"]
    end
```

## Pieces

- **Base image** — `lscr.io/linuxserver/webtop:ubuntu-xfce`:
  Ubuntu + XFCE streamed with KasmVNC (`:3000` HTTP, `:3001` HTTPS
  self-signed), s6-overlay init, persistent home at `/config`.
- **MCP server** — `mcp/server.ts`, a single dependency-free
  TypeScript file on Bun. JSON-RPC 2.0 over HTTP, bearer-token auth
  with constant-time comparison, fail-closed startup (missing or
  short `MCP_TOKEN` = refuse to start). Input via `xdotool`,
  screenshots via `scrot`, both against the streamed X display.
- **s6 service** — `s6/jridi-mcp/` registers the MCP server next to
  the desktop session so both come up together.
- **Compose** — `docker-compose.yml` wires ports to `BIND_ADDRESS`
  only, requires both secrets at render time, healthchecks the
  desktop endpoint, and names its volume
  (`jridi-os.desktop.config`) explicitly.

## Design choices

- **One file, no dependencies** for the MCP server: the whole
  attack surface fits in one screenful of review.
- **Env-only configuration**: nothing machine-specific is
  hard-coded, so the template carries no one's deployment details.
- **Loopback default**: remote access is an explicit opt-in to a
  mesh/VPN address, never a default.
- **Persistent home volume**: the desktop is a place, not a
  throwaway — sign-ins and tabs survive restarts. That convenience
  is also the risk; see [../SECURITY.md](../SECURITY.md).
