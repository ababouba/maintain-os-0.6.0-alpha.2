import type { Permission } from "./authz";

// Declarative work-order state machine (REQ-PLT-022..025). Guards live in workorders.ts.
export const WO_STATUSES = ["draft", "planned", "approved", "scheduled", "in_progress", "on_hold", "completed", "closed", "cancelled"] as const;
export type WoStatus = (typeof WO_STATUSES)[number];
export const OPEN_STATUSES: WoStatus[] = ["draft", "planned", "approved", "scheduled", "in_progress", "on_hold"];
export const WO_TYPES = ["corrective", "preventive", "inspection", "emergency", "condition"] as const;

export type Action =
  | "plan" | "approve" | "schedule" | "start" | "emergency_start" | "hold" | "resume" | "complete" | "close" | "cancel";

export type TransitionDef = { action: Action; from: WoStatus[]; to: WoStatus; perm: Permission };

export const TRANSITIONS: TransitionDef[] = [
  { action: "plan", from: ["draft"], to: "planned", perm: "wo.plan" },
  { action: "approve", from: ["planned"], to: "approved", perm: "wo.approve" },
  { action: "schedule", from: ["approved"], to: "scheduled", perm: "wo.plan" },
  { action: "start", from: ["approved", "scheduled"], to: "in_progress", perm: "wo.execute" },
  { action: "emergency_start", from: ["draft", "planned"], to: "in_progress", perm: "wo.execute" },
  { action: "hold", from: ["in_progress"], to: "on_hold", perm: "wo.execute" },
  { action: "resume", from: ["on_hold"], to: "in_progress", perm: "wo.execute" },
  { action: "complete", from: ["in_progress"], to: "completed", perm: "wo.execute" },
  { action: "close", from: ["completed"], to: "closed", perm: "wo.close" },
  { action: "cancel", from: ["draft", "planned", "approved", "scheduled", "on_hold"], to: "cancelled", perm: "wo.plan" },
];

export const findTransition = (status: WoStatus, action: string) =>
  TRANSITIONS.find((t) => t.action === action && t.from.includes(status));

export function availableActions(status: WoStatus, type: string): TransitionDef[] {
  return TRANSITIONS.filter((t) => t.from.includes(status) && (t.action !== "emergency_start" || type === "emergency"));
}

export const SLA_HOURS: Record<number, number> = { 1: 4, 2: 24, 3: 24 * 7, 4: 24 * 30 };
