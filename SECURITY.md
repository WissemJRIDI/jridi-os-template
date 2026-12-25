# Security policy & threat model

**Read this before deploying. This software is remote code execution
by design.**

## What this is, honestly

JRIDI OS gives an AI client full control of a desktop: screenshots,
mouse, keyboard, and **arbitrary shell commands** (`run_shell`). That
is the feature. It also means:

- Anyone who obtains the **MCP token** can run any command inside the
  container as the desktop user, read everything in the persistent
  home volume (`/config` — files, browser sessions, sign-ins), and
  read/write the shared host folder (`/mnt/workspace`) if mounted.
- Anyone who obtains the **desktop password** gets the same access
  interactively through the browser.
- An AI agent connected to this MCP server can be manipulated by
  prompt injection (web pages, documents, messages it reads) into
  misusing that access. Only connect agents you trust, and assume
  anything reachable from the desktop is reachable by the agent.

## Threat model

| Threat | Mitigation in this template |
|---|---|
| Internet exposure of desktop/MCP ports | Ports bind to `BIND_ADDRESS`, default loopback `127.0.0.1`. You must opt in to a mesh/VPN address. Never bind a public interface. |
| Unauthenticated MCP access | Bearer token required; server **fails closed** — it refuses to start if `MCP_TOKEN` is missing or < 32 chars. Token comparison is constant-time. |
| Weak/guessed credentials | You must set `DESKTOP_PASSWORD` and `MCP_TOKEN` yourself; compose refuses to render without them. Generate the token with `openssl rand -hex 32`. |
| Token/password leakage via git | `.env` is git-ignored; only `.env.example` (placeholders) is committed. |
| Host filesystem exposure | Only one optional bind mount, defaulting to a dedicated `./workspace` folder. Point it at a narrow folder or remove it — never your home directory. |
| Container escape | Out of scope: run on a host you control, keep Docker and the base image updated, don't run other sensitive workloads assuming isolation from a compromised desktop. |
| Supply chain | Base image is `lscr.io/linuxserver/webtop:ubuntu-xfce` (unpinned tag) and Bun is installed via its official script. Pin the base image by digest and the Bun version if you need reproducibility. |
| Plain HTTP on the mesh | Desktop and MCP traffic is HTTP unless you use the `:3001` HTTPS endpoint (self-signed). On a mesh VPN the tunnel encrypts traffic; on a shared LAN it does not. Don't bind to a LAN you don't trust. |

## Hard rules

1. **Never expose ports 3000/3001/8788 (or your configured ports) to
   the public internet** — no port forwarding, no public bind, no
   reverse proxy without strong auth in front.
2. Treat `MCP_TOKEN` and `DESKTOP_PASSWORD` like root passwords:
   unique, long, stored in a password manager, rotated if shared.
3. Don't sign in to sensitive accounts (banking, primary email)
   inside this desktop unless you accept that a connected agent —
   or anyone with the token — can use those sessions.
4. Keep the shared folder narrow. Everything in it is agent-writable.

## Reporting a vulnerability

Please open a private security advisory on the repository (GitHub:
*Security → Advisories → Report a vulnerability*) rather than a
public issue. Include reproduction steps and impact. There is no
bug-bounty program; this is a personal open-source project.
