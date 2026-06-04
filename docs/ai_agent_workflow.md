# AI Agent Workflow

The repository is designed to be readable by Codex, Claude, Cursor, and similar
coding agents.

Default flow:

1. Read `AGENTS.md`.
2. Read the plugin README or template relevant to the task.
3. Add or update `manifest.yaml`.
4. Add or update scenario and benchmark YAML when needed.
5. Run `make validate`.
6. Run `make build`.
7. Run `make smoke`.
8. Put artifact paths in the PR summary.

Rules:

- Prefer explicit YAML over clever Python.
- Do not create custom framework APIs before concrete examples require them.
- Keep launch files short.
- Do not hide dependency installs in shell history.
- Do not commit large weights.

