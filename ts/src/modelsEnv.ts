// The suite's model env vocabulary for TS products, matching axxess_suite.defaults in Python.
import { MODEL_DEFAULTS } from "./models.ts";

type Env = Record<string, string | undefined>;

/** The value of the first name that is set (an empty string counts as set), else undefined. */
export function envFirst(env: Env, ...names: string[]): string | undefined {
  for (const name of names) {
    if (Object.prototype.hasOwnProperty.call(env, name) && env[name] !== undefined) return env[name];
  }
  return undefined;
}

/**
 * True when AXXESS_SUITE_PAID_MODELS, or an old name (CALLISMATIC_PAID_FALLBACK,
 * AXXESS_AI_PAID_PROVIDERS), turns paid providers on. The first one that is set decides.
 */
export function paidModelsEnabled(env: Env): boolean {
  const paid = MODEL_DEFAULTS.paid_models;
  const value = (envFirst(env, paid.env, ...paid.aliases) ?? "").trim().toLowerCase();
  return (paid.enabled_values as readonly string[]).includes(value);
}

/** The free Groq chain's model ids: primary, then fallback. GROQ_FALLBACK_MODEL_ID="" drops it. */
export function groqModelIds(env: Env): string[] {
  const ids = [
    envFirst(env, "GROQ_MODEL_ID") ?? MODEL_DEFAULTS.groq.model_id,
    envFirst(env, "GROQ_FALLBACK_MODEL_ID") ?? MODEL_DEFAULTS.groq.fallback_model_id,
  ].filter((id) => id);
  return [...new Set(ids)];
}

/** Groq max_tokens: GROQ_MAX_TOKENS, else the suite default (2000, the free tier's per-minute budget). */
export function groqMaxTokens(env: Env): number {
  const raw = envFirst(env, "GROQ_MAX_TOKENS");
  const parsed = raw === undefined || raw.trim() === "" ? NaN : Number(raw);
  return Number.isInteger(parsed) && parsed > 0 ? parsed : MODEL_DEFAULTS.groq.max_tokens;
}
