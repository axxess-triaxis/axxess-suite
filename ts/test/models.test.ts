import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { describe, it } from "node:test";
import {
  BEDROCK_DEFAULT_MODEL_ID,
  GROQ_DEFAULT_FALLBACK_MODEL_ID,
  GROQ_DEFAULT_MODEL_ID,
  MODEL_DEFAULTS,
} from "../src/models.ts";
import { envFirst, groqMaxTokens, groqModelIds, paidModelsEnabled } from "../src/modelsEnv.ts";

describe("generated model defaults", () => {
  it("match defaults/models.json, the single source", () => {
    const url = new URL("../../src/axxess_suite/defaults/models.json", import.meta.url);
    const { _comment, ...json } = JSON.parse(readFileSync(url, "utf8"));
    assert.deepEqual(JSON.parse(JSON.stringify(MODEL_DEFAULTS)), json);
  });

  it("carry the values AXXESS's groqProvider and Callismatic use today", () => {
    assert.equal(GROQ_DEFAULT_MODEL_ID, "openai/gpt-oss-120b");
    assert.equal(GROQ_DEFAULT_FALLBACK_MODEL_ID, "openai/gpt-oss-20b");
    assert.equal(MODEL_DEFAULTS.groq.max_tokens, 2000);
    assert.equal(MODEL_DEFAULTS.groq.temperature, 0.2);
    assert.equal(BEDROCK_DEFAULT_MODEL_ID, "global.anthropic.claude-sonnet-4-6");
  });
});

describe("model env vocabulary", () => {
  it("reads the first name that is set, empty included", () => {
    assert.equal(envFirst({ B: "", C: "c" }, "A", "B", "C"), "");
    assert.equal(envFirst({}, "A"), undefined);
  });

  it("turns paid providers on by the suite name or an old alias", () => {
    assert.equal(paidModelsEnabled({}), false);
    assert.equal(paidModelsEnabled({ AXXESS_SUITE_PAID_MODELS: "enabled" }), true);
    assert.equal(paidModelsEnabled({ AXXESS_AI_PAID_PROVIDERS: "enabled" }), true);
    assert.equal(paidModelsEnabled({ CALLISMATIC_PAID_FALLBACK: "1" }), true);
    assert.equal(paidModelsEnabled({ AXXESS_SUITE_PAID_MODELS: "no", CALLISMATIC_PAID_FALLBACK: "1" }), false);
  });

  it("builds the Groq chain and drops an empty fallback", () => {
    assert.deepEqual(groqModelIds({}), ["openai/gpt-oss-120b", "openai/gpt-oss-20b"]);
    assert.deepEqual(groqModelIds({ GROQ_FALLBACK_MODEL_ID: "" }), ["openai/gpt-oss-120b"]);
    assert.deepEqual(groqModelIds({ GROQ_MODEL_ID: "a", GROQ_FALLBACK_MODEL_ID: "a" }), ["a"]);
  });

  it("uses GROQ_MAX_TOKENS only when it is a positive integer", () => {
    assert.equal(groqMaxTokens({}), 2000);
    assert.equal(groqMaxTokens({ GROQ_MAX_TOKENS: "500" }), 500);
    assert.equal(groqMaxTokens({ GROQ_MAX_TOKENS: "lots" }), 2000);
    assert.equal(groqMaxTokens({ GROQ_MAX_TOKENS: "" }), 2000);
  });
});
