// The suite's one stage switch and the production-identifier guard, mirroring
// axxess_suite.stage and axxess_suite.registry in Python. No dependencies.
import { PROD_REGISTRY } from "./prodRegistry.ts";

type Env = Record<string, string | undefined>;

export type Stage = (typeof PROD_REGISTRY.stage.values)[number];

export class StageError extends Error {}
export class ProductionIdentifierError extends Error {}

const ALIASES: Record<string, string> = PROD_REGISTRY.stage.aliases;
const STAGES: readonly string[] = PROD_REGISTRY.stage.values;
const PROD_HOSTS: readonly string[] = PROD_REGISTRY.production_hosts;
const PROD_BUS_ARNS: readonly string[] = PROD_REGISTRY.still.prod_bus_arns;

/** development, staging or production from AXXESS_SUITE_STAGE. Unset means development. */
export function currentStage(env: Env = process.env): Stage {
  const raw = (env[PROD_REGISTRY.stage.env] ?? "").trim().toLowerCase();
  if (!raw) return PROD_REGISTRY.stage.default;
  const stage = ALIASES[raw] ?? raw;
  if (!STAGES.includes(stage)) {
    throw new StageError(`${PROD_REGISTRY.stage.env}=${raw} is not one of ${STAGES.join(", ")}`);
  }
  return stage as Stage;
}

function hostOf(value: string): string {
  const text = value.trim().toLowerCase();
  if (text.includes("://")) {
    try {
      return new URL(text).hostname.replace(/\.$/, "");
    } catch {
      return "";
    }
  }
  return text.split("/")[0].split(":")[0].replace(/\.$/, "");
}

/** True for a production STILL bus ARN, or a URL or host on a production host. */
export function isProductionIdentifier(value: string | null | undefined): boolean {
  const text = value?.trim();
  if (!text) return false;
  if (PROD_BUS_ARNS.includes(text)) return true;
  if (text.startsWith("arn:aws:events:") && text.endsWith(`:event-bus/${PROD_REGISTRY.still.prod_bus_name}`)) {
    return true;
  }
  return PROD_HOSTS.includes(hostOf(text));
}

// Code-point order, the same as Python's sorted() in axxess_suite.registry.
function byCodePoint(a: string, b: string): number {
  if (a === b) return 0;
  return a < b ? -1 : 1;
}

/** Throw if a non-production stage is configured with any production identifier. */
export function requireNotProduction(stage: Stage, values: Record<string, string | null | undefined>): void {
  if (stage === "production") return;
  const bad = Object.entries(values)
    .filter(([, value]) => isProductionIdentifier(value))
    .map(([name]) => name)
    .sort(byCodePoint);
  if (bad.length > 0) {
    throw new ProductionIdentifierError(`A ${stage} run is configured with production identifiers: ${bad.join(", ")}`);
  }
}

/** Real messages, calls and payments: production only, unless AXXESS_SUITE_SIDE_EFFECTS=enabled. */
export function sideEffectsAllowed(env: Env = process.env): boolean {
  if (currentStage(env) === "production") return true;
  return (env.AXXESS_SUITE_SIDE_EFFECTS ?? "").trim().toLowerCase() === "enabled";
}
