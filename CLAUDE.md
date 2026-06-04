# CLAUDE.md

Use `AGENTS.md` as the source of truth for project rules.

Short version:

- This is a Nav2 experimentation layer, not a replacement navigation framework.
- Keep work inside Nav2 plugin boundaries whenever possible.
- Add or update plugin manifests, scenario YAML, benchmark YAML, and docs together.
- Run `make build` and `make smoke` before handing off changes.
- Use `make smoke-ros` when validating loopback execution changes.
