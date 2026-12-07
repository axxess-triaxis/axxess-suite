# axxess-suite

The shared kit for the **AXXESS Suite**: AXXESS TRIaxis, Callismatic, Omnidamus, PORT4LLEO and
Linksmarty, with STILL as the harness (its contract ships as `still-client` from the STILL repo)
and RepoWatch in CI/CD. Private. Products pin it by tag.

## What is in it (v0.5.0)

| Part | What |
| --- | --- |
| `src/axxess_suite/defaults/models.json` | The model defaults (Groq chain, Nebius, Bedrock, paid-provider switch). The single source: the TS kit (v0.2.0) is generated from it. |
| `axxess_suite.defaults` | Reads that file; `paid_models_enabled()`; `env_first()`. Standard library only. |
| `axxess_suite.models` | `build_model(bedrock_region=..., bedrock_only=False)`: Callismatic's model chain, unchanged, with the region passed explicitly. Needs the `models` extra (`strands-agents`, `boto3`). |
| `src/axxess_suite/defaults/prod_registry.json` | Production identifiers: the STILL production bus, the production custom domains, the known staging hosts, and the `AXXESS_SUITE_STAGE` vocabulary. Never `*.vercel.app`. PORT4LLEO and Linksmarty production hosts are pending (D6, D10). |
| `axxess_suite.registry` | `is_production_identifier(value)`, `require_not_production(stage, **values)`. Standard library only. |
| `axxess_suite.stage` | `current_stage()` (development, staging, production; unset is development), `require_staging()`, `side_effects_allowed()` (production, or `AXXESS_SUITE_SIDE_EFFECTS=enabled`), `guard(**values)`. Standard library only. |
| `axxess_suite.secrets` | `load_secret(arn)`, `load_json_secret_into_env(arn, file_keys=..., overwrite=...)`: Callismatic's cold-start secret bootstrap, generalised. Needs `boto3` at runtime. |
| `.github/workflows/render-deploy.yml` | Reusable Render deploy (step 10): guard (`scripts/render_deploy_guard.py`: staging never targets a production host, production only targets a registered one, the hook must be `https://api.render.com/deploy/...`), deploy hook, wait for health. Runs in the GitHub environment named by `stage`, so production can require a reviewer. Callers pass `deploy-hook` and a read-only `suite-token`. Default `suite-ref` is `v0.4.0`. |
| `.github/workflows/python-ci.yml` | Reusable Python CI: hash-locked wheels-only install, `src` on `PYTHONPATH`, job named `pytest`. |
| `.github/workflows/next-ci.yml` | Reusable CI for the pnpm + Next.js apps (PORT4LLEO, Linksmarty; step 11): typecheck, lint, Vitest, an optional extra check, build, Playwright, all on the same action majors. Each command is an input (`""` skips it); `emulator-command` runs in a second job with Java (Linksmarty's Firestore emulator). The job is named `vitest + playwright` so RepoWatch sees the test run. The suite's CI runs it on `tests/fixtures/next-app`. |
| `.github/workflows/repowatch.yml` | Reusable RepoWatch audit (step 12): runs RepoWatch, pinned by commit SHA (`repowatch-ref`), on the caller's org or a `repos` list, uploads the JSON and HTML report plus a Markdown summary, and with `fail-on` (for example `dependabot:high,pii,untested_deploys`) fails the job. Report-only by default. Optional `token` secret for Dependabot alerts on other repos. |
| `.github/workflows/repowatch-weekly.yml` | Every Monday: `repowatch.yml` on the six suite repos and RepoWatch, then one open issue labelled `repowatch` is updated with the summary. Optional `REPOWATCH_TOKEN` secret. |
| `ts/` (`@axxess-suite/kit`, v0.3.0): `prodRegistry.ts` (generated) and `stage.ts` (`currentStage`, `isProductionIdentifier`, `requireNotProduction`, `sideEffectsAllowed`) | Same rules as the Python modules. |
| `ts/` (`@axxess-suite/kit`, since v0.2.0) | TS kit for AXXESS, PORT4LLEO and Linksmarty: `models.ts` **generated** from `models.json` (`node ts/scripts/generate-models.mjs`; CI fails if stale), `paidModelsEnabled()`, `groqModelIds()`, `groqMaxTokens()`, and `findPublicSecrets()` (the `NEXT_PUBLIC_` secret guard lifted from PORT4LLEO). No dependencies; plain `.ts` with explicit `.ts` imports (needs `allowImportingTsExtensions`, or a bundler that resolves them). |

```python
from axxess_suite.models import build_model

model = build_model(bedrock_region="us-west-2")                       # Callismatic today
model = build_model(bedrock_region="us-east-1", bedrock_only=True)    # Omnidamus today
```

## Environment names

| Name | Meaning | Old names still read |
| --- | --- | --- |
| `GROQ_API_KEY`, `GROQ_MODEL_ID`, `GROQ_FALLBACK_MODEL_ID` (empty drops it), `GROQ_MAX_TOKENS`, `GROQ_BASE_URL` | Free Groq chain | |
| `NEBIUS_API_KEY`, `NEBIUS_MODEL_ID`, `NEBIUS_BASE_URL`, `NEBIUS_MAX_TOKENS` | Nebius Token Factory | |
| `BEDROCK_REGION` | Overrides the region the product passes | |
| `BEDROCK_MODEL_ID` | Bedrock model | `OMNIDAMUS_BEDROCK_MODEL_ID` |
| `AXXESS_SUITE_PAID_MODELS` (`1`, `true`, `yes`, `enabled`) | Paid providers join after Groq | `CALLISMATIC_PAID_FALLBACK`, `AXXESS_AI_PAID_PROVIDERS` |

## Installing in a product

```
axxess-suite[models] @ git+https://github.com/axxess-triaxis/axxess-suite@v0.5.0
```

The repo is private, so a product build needs read access: a fine-grained read-only token as a
build secret, or a GitHub App token. That choice is open (plan risk "Private dependencies").

## Development

```
uv pip compile requirements-dev.in --generate-hashes --only-binary :all: --python-version 3.12 \
  --python-platform x86_64-manylinux_2_28 --exclude-newer <7 days ago> -o requirements-dev.txt
PYTHONPATH=src pytest
```

Plan of record: `docs/refactor-survey.md` in `triaxis-private` (steps 7-12 build this repo).
