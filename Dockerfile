FROM lscr.io/linuxserver/webtop:ubuntu-xfce

LABEL org.opencontainers.image.title="JRIDI OS" \
      org.opencontainers.image.description="Browser-streamed Ubuntu desktop with a computer-use MCP server"

SHELL ["/bin/bash", "-o", "pipefail", "-c"]

# Computer-use tooling + Bun runtime for the MCP server.
# NOTE: Bun is installed via its official install script; pin a Bun
# version here if your threat model requires reproducible builds.
# apt versions are deliberately unpinned: the base image tag floats,
# so pinned versions would break whenever Ubuntu archives rotate.
# hadolint ignore=DL3008
RUN apt-get update && apt-get install -y --no-install-recommends \
      xdotool scrot curl unzip ca-certificates \
    && curl -fsSL https://bun.sh/install | BUN_INSTALL=/usr/local bash \
    && rm -rf /var/lib/apt/lists/*

# MCP server (single file, no dependencies)
COPY mcp/server.ts /opt/jridi-os-mcp/server.ts

# s6 service: start the MCP server alongside the desktop
COPY s6/jridi-mcp /etc/s6-overlay/s6-rc.d/jridi-mcp
RUN chmod +x /etc/s6-overlay/s6-rc.d/jridi-mcp/run \
    && touch /etc/s6-overlay/s6-rc.d/user/contents.d/jridi-mcp
