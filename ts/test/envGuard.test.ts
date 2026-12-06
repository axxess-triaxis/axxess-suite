// Ported from PORT4LLEO tests/env-guard.test.ts (vitest) to node:test.
import assert from "node:assert/strict";
import { describe, it } from "node:test";
import { findPublicSecrets } from "../src/envGuard.ts";

// Built at runtime so no secret-shaped literal sits in the repo for scanners to flag.
const fake = (prefix: string) => prefix + "x".repeat(36);

describe("findPublicSecrets", () => {
  it("flags secret-shaped values in NEXT_PUBLIC_ vars", () => {
    const problems = findPublicSecrets({
      NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY: fake("sbp_"),
      NEXT_PUBLIC_A: fake("sb_secret_"),
      NEXT_PUBLIC_B: fake("ghp_"),
      NEXT_PUBLIC_C: "-----BEGIN RSA PRIVATE KEY-----\nabc",
    });
    assert.equal(problems.length, 4);
    assert.equal(problems[0], "NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY looks like a Supabase personal access token");
    assert.ok(!problems.join().includes("xxxx")); // never echoes the value
  });

  it("allows real public keys and ignores server-only vars", () => {
    assert.deepEqual(
      findPublicSecrets({
        NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY: fake("sb_publishable_"),
        NEXT_PUBLIC_SUPABASE_URL: "https://abc.supabase.co",
        SUPABASE_SECRET_KEY: fake("sb_secret_"),
        GITHUB_APP_PRIVATE_KEY: "-----BEGIN RSA PRIVATE KEY-----",
      }),
      [],
    );
  });
});
