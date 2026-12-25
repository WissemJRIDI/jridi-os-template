# Changelog

All notable changes to this project are documented here.
Format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/);
versioning follows [Semantic Versioning](https://semver.org/).

## [Unreleased]

### Added

- Real-capture demo (GIF + captioned MP4 + .srt in `docs/assets/`,
  recorder in `scripts/record_real_demo.py`) replacing the earlier
  illustration: live MCP session on a headless Xvfb desktop.
- README funnel with demo, Mermaid architecture,
  threat-model summary, limitations and status tables.
- Docs: getting started, architecture, reference (tools/env/ports).
- Health files: issue forms, PR template, dependabot, SUPPORT,
  editorconfig; CI link-check and secret-pattern scan.
- Social preview image (1280x640).

## [0.1.0] - 2026-12-25

First public template release, sanitized from a personal deployment.

### Added

- Browser-streamed Ubuntu/XFCE desktop (linuxserver/webtop, KasmVNC)
  with persistent home volume.
- Computer-use MCP server (`mcp/server.ts`, Bun, no dependencies):
  `screenshot`, `mouse_move`, `left_click`, `type_text`, `key`,
  `run_shell`, `desktop_resolution` over JSON-RPC 2.0 / HTTP.
- All machine-specific values (bind address, ports, user, mounts,
  timezone) moved to `.env`; see `.env.example`.
- `SECURITY.md` with an explicit threat model.

### Security

- MCP server fails closed: refuses to start without an `MCP_TOKEN`
  of at least 32 characters; constant-time token comparison.
- Ports bind to loopback by default; mesh/VPN binding is opt-in.
- Compose refuses to render without `DESKTOP_PASSWORD` and
  `MCP_TOKEN` set.
