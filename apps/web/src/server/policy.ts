import type { Permission } from "./authz";

// Risk classes (ADR-0007): R0 read, R1 notify/annotate, R2 create drafts, R3 operational change, R4 safety/control.
export type Risk = "R0" | "R1" | "R2" | "R3" | "R4";
export type Level = "inform" | "propose" | "act" | "deny";
export const RISKS: Risk[] = ["R0", "R1", "R2", "R3", "R4"];
export const LEVELS: Level[] = ["inform", "propose", "act", "deny"];

export const AGENTS = {
  "AGT-01": { name: "Triage" },
  "AGT-02": { name: "Diagnosis" },
  "AGT-13": { name: "Concierge" },
} as const;
export type AgentId = keyof typeof AGENTS;

export type ToolMeta = { risk: Risk; scope: Permission; description: string; dryRunnable: boolean };

export const TOOL_META: Record<string, ToolMeta> = {
  "assets.get": { risk: "R0", scope: "asset.read", description: "Read an asset by code or id", dryRunnable: false },
  "workorders.search": { risk: "R0", scope: "wo.read", description: "Search work orders", dryRunnable: false },
  "signals.latest": { risk: "R0", scope: "signal.read", description: "Latest signal values for an asset", dryRunnable: false },
  "notification.send": { risk: "R1", scope: "agent.read", description: "Notify users of a role", dryRunnable: true },
  "workorder.create_draft": { risk: "R2", scope: "wo.create", description: "Create a DRAFT work order", dryRunnable: true },
  "workorder.approve": { risk: "R4", scope: "wo.approve", description: "Approve a work order (humans only)", dryRunnable: false },
  "ot.write": { risk: "R4", scope: "wo.approve", description: "Write to plant controls (never allowed)", dryRunnable: false },
};

// Autonomy matrix seed (ADR-0023): versioned data, deny by default for anything not listed.
export const DEFAULT_MATRIX: Record<string, Record<Risk, Level>> = {
  "AGT-01": { R0: "act", R1: "act", R2: "propose", R3: "deny", R4: "deny" },
  "AGT-02": { R0: "act", R1: "inform", R2: "propose", R3: "deny", R4: "deny" },
  "AGT-13": { R0: "act", R1: "propose", R2: "propose", R3: "deny", R4: "deny" },
};
