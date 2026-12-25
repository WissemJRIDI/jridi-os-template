# Contributing

Thanks for your interest. This is a small, personal project; issues
and focused pull requests are welcome.

## Ground rules

- **Security first.** Anything that weakens the defaults in
  `SECURITY.md` (bind address, fail-closed token check, required
  secrets) will not be merged. If your change touches auth, ports,
  or mounts, say so explicitly in the PR description.
- **No secrets, ever.** Never commit a real `.env`, token, password,
  IP address of a real deployment, or host path from your machine.
  Use placeholders (`127.0.0.1`, `change-me-…`, `./workspace`).
- **Keep it small.** The MCP server is one dependency-free file on
  purpose. New tools should follow the existing pattern; new
  dependencies need a strong justification.

## Development

```sh
cp .env.example .env   # set DESKTOP_PASSWORD and MCP_TOKEN
docker compose up -d --build
docker compose logs -f
```

The MCP server alone can be syntax-checked without Docker:

```sh
bun build mcp/server.ts --target=bun --outfile=/dev/null
```

CI builds the Docker image and renders the compose file with dummy
values on every push and pull request.

## Pull requests

- One change per PR, with a short description of what and why.
- Update `CHANGELOG.md` under *Unreleased*.
- By contributing you agree your contribution is licensed under the
  MIT License (see `LICENSE`).
