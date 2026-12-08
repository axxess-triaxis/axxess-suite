# AGENTS.md

Guidance for AI coding agents (Claude Code, Codex, Copilot, Cursor and others) working in this repository.

## Purpose

The shared kit for the AXXESS Suite (AXXESS TRIaxis, Callismatic, Omnidamus, PORT4LLEO, Linksmarty): model defaults, registries and guards. Products pin a release wheel by URL and hash.

## Repository map

- `src/axxess_suite/`: the Python kit; `defaults/` holds the source-of-truth JSON (for example `models.json`)
- `ts/`: the TypeScript kit; generated files come from `src/axxess_suite/defaults`
- `scripts/render_deploy_guard.py`: deploy guard
- `tests/`: pytest suites

## Commands

```bash
pip install -r requirements-dev.txt
PYTHONPATH=src python -m pytest -q
(cd ts && node scripts/generate-models.mjs --check && node scripts/generate-registry.mjs --check)
(cd ts && node --test "test/**/*.test.ts")
```

## CI

`ci.yml` runs the shared Python CI and, in `ts/`, the generated-file checks and `node --test`.

## Rules

- Edit defaults only in `src/axxess_suite/defaults/`, then regenerate the TS files; never hand-edit generated TS files.
- Products pin releases by hash: changes ship as a new tagged release, never by moving a tag.
- Never put secrets in defaults or registries.
- Never commit secrets, tokens or `.env` files; document new variables by name only.
- Keep changes small and focused; match the style of the surrounding code.

## Further reading

- `README.md`: what is in each release
