// Ported from PORT4LLEO tests/env-guard.test.ts (vitest) to node:test.
import assert from "node:assert/strict";
import { describe, it } from "node:test";
import { findPublicSecrets } from "../src/envGuard.ts";

// Built at runtime so no secret-shaped literal sits in the repo for scanners to flag.
const fake = (prefix: string) => prefix + "x".repeat(36);
const b64url = (s: string) => Buffer.from(s).toString("base64url");
const jwt = (payload: object) =>
  [b64url(JSON.stringify({ alg: "HS256", typ: "JWT" })), b64url(JSON.stringify(payload)), "x".repeat(43)].join(".");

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

  it("flags tokens behind a prefix such as Bearer or token=", () => {
    assert.deepEqual(
      findPublicSecrets({
        NEXT_PUBLIC_A: `Bearer ${fake("ghp_")}`,
        NEXT_PUBLIC_B: `token=${fake("github_pat_")}`,
        NEXT_PUBLIC_C: `Authorization: Bearer ${fake("sbp_")}`,
        NEXT_PUBLIC_D: `key=${fake("sb_secret_")}`,
        NEXT_PUBLIC_E: `Bearer ${jwt({ iss: "supabase", role: "service_role" })}`,
      }),
      [
        "NEXT_PUBLIC_A looks like a GitHub token",
        "NEXT_PUBLIC_B looks like a GitHub token",
        "NEXT_PUBLIC_C looks like a Supabase personal access token",
        "NEXT_PUBLIC_D looks like a Supabase secret key",
        "NEXT_PUBLIC_E looks like a Supabase service_role JWT",
      ],
    );
  });

  it("flags tokens joined to a name by an underscore (fails closed)", () => {
    assert.deepEqual(
      findPublicSecrets({
        NEXT_PUBLIC_A: `KEY_${fake("ghp_")}`,
        NEXT_PUBLIC_B: `MY_${fake("sbp_")}`,
        NEXT_PUBLIC_C: "release_ghp_" + "a".repeat(40),
      }),
      [
        "NEXT_PUBLIC_A looks like a GitHub token",
        "NEXT_PUBLIC_B looks like a Supabase personal access token",
        "NEXT_PUBLIC_C looks like a GitHub token",
      ],
    );
  });

  it("decodes a JWT joined to a name, and judges it by its role", () => {
    assert.deepEqual(
      findPublicSecrets({
        NEXT_PUBLIC_A: `KEY_${jwt({ role: "service_role", iss: "supabase" })}`,
        NEXT_PUBLIC_B: `abc${jwt({ iss: "supabase", role: "service_role" })}`,
        NEXT_PUBLIC_C: `abceyJ.foo.${jwt({ role: "service_role" })}`, // overlaps a decoy candidate
        NEXT_PUBLIC_D: [b64url('{"alg":"HS256"}'), b64url('{"\\u0072ole":"service_\\u0072ole"}'), "sig"].join("."),
        NEXT_PUBLIC_ANON: `KEY_${jwt({ role: "anon", iss: "supabase" })}`,
        NEXT_PUBLIC_TEXT: "see_eyJ.docs.page",
      }),
      [
        "NEXT_PUBLIC_A looks like a Supabase service_role JWT",
        "NEXT_PUBLIC_B looks like a Supabase service_role JWT",
        "NEXT_PUBLIC_C looks like a Supabase service_role JWT",
        "NEXT_PUBLIC_D looks like a Supabase service_role JWT",
      ],
    );
  });

  it("stays fast on long adversarial values", () => {
    const start = performance.now();
    findPublicSecrets({
      NEXT_PUBLIC_A: "eyJ".repeat(44_000),
      NEXT_PUBLIC_B: "eyJ.".repeat(33_000),
      NEXT_PUBLIC_C: "ghp_".repeat(33_000),
    });
    assert.ok(performance.now() - start < 1000, "guard took over a second on a 132 KB value");
  });

  it("does not match a prefix inside a longer word", () => {
    assert.deepEqual(findPublicSecrets({ NEXT_PUBLIC_A: "xghp_" + "a".repeat(40), NEXT_PUBLIC_B: "9sbp_" + "a".repeat(40) }), []);
  });

  it("flags a service_role JWT whatever the order of its payload fields", () => {
    for (const payload of [
      { iss: "supabase", ref: "abc", role: "service_role", iat: 1, exp: 2 },
      { role: "service_role", iss: "supabase", ref: "abc" },
      { iat: 1, role: "service_role" },
    ]) {
      assert.deepEqual(findPublicSecrets({ NEXT_PUBLIC_SUPABASE_ANON_KEY: jwt(payload) }), [
        "NEXT_PUBLIC_SUPABASE_ANON_KEY looks like a Supabase service_role JWT",
      ]);
    }
  });

  it("allows real public keys and ignores server-only vars", () => {
    assert.deepEqual(
      findPublicSecrets({
        NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY: fake("sb_publishable_"),
        NEXT_PUBLIC_SUPABASE_ANON_KEY: jwt({ iss: "supabase", ref: "abc", role: "anon", iat: 1, exp: 2 }),
        NEXT_PUBLIC_ANON_ROLE_FIRST: jwt({ role: "anon", iss: "supabase" }),
        NEXT_PUBLIC_SUPABASE_URL: "https://abc.supabase.co",
        NEXT_PUBLIC_APP_NAME: "github_patterns_and_ghp_notes",
        SUPABASE_SECRET_KEY: fake("sb_secret_"),
        SUPABASE_SERVICE_ROLE_KEY: jwt({ role: "service_role" }),
        GITHUB_APP_PRIVATE_KEY: "-----BEGIN RSA PRIVATE KEY-----",
      }),
      [],
    );
  });

  it("treats malformed JWT-shaped values as no finding", () => {
    const header = b64url(JSON.stringify({ alg: "HS256" }));
    assert.deepEqual(
      findPublicSecrets({
        NEXT_PUBLIC_A: `${header}.!!!not-base64!!!.sig`,
        NEXT_PUBLIC_B: `${header}.${b64url("not json")}.sig`,
        NEXT_PUBLIC_C: `${header}.${b64url('"service_role"')}.sig`,
        NEXT_PUBLIC_D: `${header}.${b64url('["service_role"]')}.sig`,
        NEXT_PUBLIC_E: `${header}.${b64url('{"role":"service_role"')}.sig`,
        NEXT_PUBLIC_F: `${header}.a.sig`,
        NEXT_PUBLIC_G: "eyJ",
      }),
      [],
    );
  });
});
