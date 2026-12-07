"""AXXESS Suite shared kit.

Modules:
    defaults  -- the model defaults in defaults/models.json (no third-party imports)
    models    -- the Strands model chain (needs the "models" extra: strands-agents, boto3)
    registry  -- production identifiers in defaults/prod_registry.json
    stage     -- AXXESS_SUITE_STAGE, require_staging(), side_effects_allowed(), guard()
    secrets   -- load a JSON secret from Secrets Manager into os.environ (needs boto3)
"""

__version__ = "0.6.0"
