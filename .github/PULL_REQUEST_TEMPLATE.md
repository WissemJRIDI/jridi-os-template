## What and why

<!-- One change per PR. What does it do, and why? -->

## Security surface

- [ ] This change does not touch auth, ports, bind address, or mounts
- [ ] Or: it does, and here is exactly how the defaults stay safe:

## Checklist

- [ ] No real secrets, IPs, host paths, or personal data anywhere
- [ ] `docker compose config` renders with dummy env
- [ ] MCP server still fails closed without a 32+ char token
- [ ] CHANGELOG.md updated under Unreleased
- [ ] Docs updated if behavior/config changed
