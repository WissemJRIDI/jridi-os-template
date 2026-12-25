# JRIDI OS

**Your own agentic desktop, self-hosted** — a browser-streamed Ubuntu
desktop plus a computer-use MCP server your AI client can drive.

[![CI](https://github.com/WissemJRIDI/jridi-os-template/actions/workflows/ci.yml/badge.svg)](https://github.com/WissemJRIDI/jridi-os-template/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Docker Compose](https://img.shields.io/badge/docker-compose-2496ED.svg)](docker-compose.yml)
[![MCP](https://img.shields.io/badge/MCP-JSON--RPC%202.0-purple.svg)](docs/reference.md)

[Quick start](#quick-start) · [Architecture](docs/architecture.md) ·
[Reference](docs/reference.md) · [Security](SECURITY.md) ·
[Changelog](CHANGELOG.md) · [Report a bug](https://github.com/WissemJRIDI/jridi-os-template/issues/new/choose)

![Real screen capture: building the MCP server, fail-closed start, initialize, tools/list, run_shell, screenshot, mouse click and typing via xdotool, 401 without a token](docs/assets/demo.gif)

*Real capture, not an illustration: `bun build`, the fail-closed start
without a token, then a live JSON-RPC session against the MCP server on
a headless Xvfb desktop with a dummy token — including the actual frame
returned by the `screenshot` tool and a button clicked / text typed via
`left_click` + `type_text`. MP4 with captions:
[docs/assets/demo.mp4](docs/assets/demo.mp4) +
[demo.srt](docs/assets/demo.srt); re-record with
[`scripts/record_real_demo.py`](scripts/record_real_demo.py). The
deployed desktop is Ubuntu/XFCE streamed via KasmVNC; the capture uses
Xvfb with the same server and scrot/xdotool tooling.*

> [!CAUTION]
> **Read [SECURITY.md](SECURITY.md) before deploying.** The MCP server
> is remote code execution by design: whoever holds the MCP token
> controls this desktop. Loopback or private mesh only — never the
> public internet.

## Highlights

- **Desktop in a browser** — Ubuntu + XFCE via
  [linuxserver/webtop](https://github.com/linuxserver/docker-webtop)
  and KasmVNC; persistent home in a Docker volume, so files,
  sign-ins, and tabs survive restarts.
- **Computer-use MCP** — one dependency-free TypeScript file
  (`mcp/server.ts`, Bun), JSON-RPC 2.0 over HTTP, bearer-token auth.
  Tools: `screenshot`, `mouse_move`, `left_click`, `type_text`,
  `key`, `run_shell`, `desktop_resolution`.
- **Fail-closed by default** — the MCP server refuses to start
  without a token of at least 32 characters; compose refuses to
  render without your desktop password and token.
- **Loopback by default** — every port binds `BIND_ADDRESS`
  (default `127.0.0.1`); reaching it from other devices means
  opting in to a private mesh/VPN address.
- **Nothing machine-specific hard-coded** — bind address, ports,
  user, mounts, and timezone all live in `.env`.
- **Optional shared folder** — one host directory bind-mounted
  read-write at `/mnt/workspace`, removable in one line.

## Quick start

```sh
cp .env.example .env
# edit .env: set DESKTOP_PASSWORD and MCP_TOKEN
#   openssl rand -hex 32     # generates a good MCP_TOKEN
docker compose up -d --build
```

Then open `http://127.0.0.1:3000` and log in with `DESKTOP_USER` /
`DESKTOP_PASSWORD`. Full walkthrough: [docs/getting-started.md](docs/getting-started.md).

To reach the desktop from your other devices, put the host on a
private mesh VPN (NetBird, Tailscale, WireGuard, …) and set
`BIND_ADDRESS` in `.env` to the host's mesh address. Do not
port-forward these ports and do not bind `0.0.0.0` on an
internet-facing machine.

## Using the MCP server

Point any MCP client that supports HTTP transport at
`http://<BIND_ADDRESS>:8788` with header
`Authorization: Bearer <your MCP_TOKEN>`. Tool and variable
reference: [docs/reference.md](docs/reference.md).

## How it works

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

The MCP server drives the same X display the browser streams, using
`xdotool` for input and `scrot` for screenshots. It runs as an s6
service next to the desktop. Ports bind to `BIND_ADDRESS` only.
Deep dive: [docs/architecture.md](docs/architecture.md).

## Threat model, in one table

| Threat | Mitigation in this template |
|---|---|
| Internet exposure | Loopback bind by default; mesh/VPN opt-in; never public |
| Unauthenticated MCP access | Bearer token required, constant-time compare, fail-closed start |
| Weak/guessed credentials | You set both secrets; compose refuses to render without them |
| Secrets leaking via git | `.env` git-ignored; only placeholders committed |
| Host filesystem exposure | One optional, narrow bind mount; removable |
| Prompt-injected agent | Assume anything reachable from the desktop is reachable by the agent — connect only agents you trust |

Full model and hard rules: [SECURITY.md](SECURITY.md).

## Limitations

- **Not a sandbox.** The agent gets a real desktop and a real shell.
  Container isolation is the only boundary; a compromised desktop
  must be treated as compromised.
- **HTTP by default.** The desktop offers an HTTPS endpoint
  (`:3001`, self-signed); MCP traffic is plain HTTP, so the mesh/VPN
  tunnel is what encrypts it. Don't bind to a LAN you don't trust.
- **Unpinned supply chain.** The base image uses a floating tag and
  Bun installs via its official script. Pin the base image by digest
  and the Bun version if you need reproducible builds.
- **Single desktop, single user.** One X display, one login, no
  multi-tenancy, no per-tool permission scopes — the token is
  all-or-nothing.
- **Template, not a product.** Sanitized from a personal deployment;
  expect to adapt ports, mounts, and update cadence yourself.

## Status

| Capability | Status |
|---|---|
| Browser desktop (KasmVNC, persistent home) | Supported |
| MCP screenshot / mouse / keyboard / shell | Supported |
| Loopback + mesh/VPN binding | Supported |
| Per-tool permission scopes | Planned |
| Pinned base image + Bun version | Planned |
| Public-internet deployment | Never — by design |

## Configuration

All configuration is via `.env` — see
[`.env.example`](.env.example) for every variable, with comments,
and [docs/reference.md](docs/reference.md) for the table.

## Contributing

Issues and focused PRs welcome. Security defaults are non-negotiable:
anything weakening the bind address, fail-closed token check, or
required secrets will not be merged. See
[CONTRIBUTING.md](CONTRIBUTING.md).

## License

MIT — see [LICENSE](LICENSE). The base image and bundled components
keep their own licenses.
