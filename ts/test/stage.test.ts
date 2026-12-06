import assert from "node:assert/strict";
import { test } from "node:test";

import { PROD_REGISTRY } from "../src/prodRegistry.ts";
import {
  ProductionIdentifierError,
  StageError,
  currentStage,
  isProductionIdentifier,
  requireNotProduction,
  sideEffectsAllowed,
} from "../src/stage.ts";

const PROD_BUS = "arn:aws:events:ap-southeast-2:227214487086:event-bus/still";

test("registry lists no Vercel hosts", () => {
  for (const host of [...PROD_REGISTRY.production_hosts, ...PROD_REGISTRY.staging_hosts]) {
    assert.ok(!host.endsWith(".vercel.app"), host);
  }
});

test("stage from AXXESS_SUITE_STAGE with aliases", () => {
  assert.equal(currentStage({}), "development");
  assert.equal(currentStage({ AXXESS_SUITE_STAGE: "prod" }), "production");
  assert.equal(currentStage({ AXXESS_SUITE_STAGE: " Staging " }), "staging");
  assert.throws(() => currentStage({ AXXESS_SUITE_STAGE: "qa" }), StageError);
});

test("production identifiers", () => {
  for (const value of [
    PROD_BUS,
    "https://landing.triaxisventures.com/api/agents/mcp",
    "https://INVESTOR.triaxisventures.com:443/x",
    "suite.triaxisventures.com/callismatic",
  ]) {
    assert.ok(isProductionIdentifier(value), value);
  }
  for (const value of [
    undefined,
    "",
    "arn:aws:events:ap-southeast-2:227214487086:event-bus/still-staging",
    "https://axxess-landing-staging.onrender.com/api/agents/mcp",
    "https://landing.triaxisventures.com.evil.example/x",
    "https://example.com/?next=https://landing.triaxisventures.com",
  ]) {
    assert.ok(!isProductionIdentifier(value), String(value));
  }
});

test("requireNotProduction names the bad values", () => {
  assert.throws(
    () => requireNotProduction("staging", { STILL_EVENT_BUS_ARN: PROD_BUS, OK: "https://axxess-lite-staging.onrender.com" }),
    (error: unknown) => error instanceof ProductionIdentifierError && /STILL_EVENT_BUS_ARN/.test(error.message),
  );
  requireNotProduction("production", { STILL_EVENT_BUS_ARN: PROD_BUS });
});

test("side effects need production or an explicit override", () => {
  assert.equal(sideEffectsAllowed({}), false);
  assert.equal(sideEffectsAllowed({ AXXESS_SUITE_STAGE: "staging" }), false);
  assert.equal(sideEffectsAllowed({ AXXESS_SUITE_STAGE: "staging", AXXESS_SUITE_SIDE_EFFECTS: "enabled" }), true);
  assert.equal(sideEffectsAllowed({ AXXESS_SUITE_STAGE: "production" }), true);
});
