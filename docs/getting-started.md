# Getting started

First success: a desktop in your browser and an MCP client that can
screenshot it. Read [../SECURITY.md](../SECURITY.md) first — this is
remote code execution by design.

## Prerequisites

- Docker with the Compose plugin, on a host you control.
- A password manager for the two secrets you are about to create.

## 1. Configure

```sh
cp .env.example .env
openssl rand -hex 32   # paste the output as MCP_TOKEN in .env
```

In `.env`, set at minimum:

- `DESKTOP_PASSWORD` — long, unique; this is the browser login.
- `MCP_TOKEN` — the generated value above (32+ characters; the
  server refuses to start with anything shorter).

Leave `BIND_ADDRESS=127.0.0.1` for now. `.env` is git-ignored;
never commit it.

## 2. Build and start

```sh
docker compose up -d --build
docker compose ps        # desktop should become (healthy)
docker compose logs -f   # watch first-boot setup
```

## 3. Open the desktop

Open `http://127.0.0.1:3000` and log in with `DESKTOP_USER`
(default `desktop`) and your `DESKTOP_PASSWORD`. Files you create
persist in the `jridi-os.desktop.config` volume across restarts.

## 4. Connect an MCP client

Point any MCP client with HTTP transport at
`http://127.0.0.1:8788` with header
`Authorization: Bearer <your MCP_TOKEN>`, then call
`tools/list` and `screenshot` to verify the loop. Tool list:
[reference.md](reference.md).

## 5. Reach it from other devices (optional)

Put the host on a private mesh VPN (NetBird, Tailscale, WireGuard,
…), set `BIND_ADDRESS` in `.env` to the host's mesh address, and
`docker compose up -d` again. Never port-forward these ports and
never bind a public interface. See [../SECURITY.md](../SECURITY.md).

## Stop / remove

```sh
docker compose down          # stop; home volume is kept
docker compose down -v       # also delete the persistent home
```
