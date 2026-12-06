import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";

// Stands in for an app's Vitest suite: next-ci.yml only needs the command to run and pass.
test("the fixture is a pnpm app with no dependencies", () => {
  const pkg = JSON.parse(readFileSync(new URL("../package.json", import.meta.url), "utf8"));
  assert.match(pkg.packageManager, /^pnpm@/);
  assert.equal(pkg.dependencies, undefined);
});
