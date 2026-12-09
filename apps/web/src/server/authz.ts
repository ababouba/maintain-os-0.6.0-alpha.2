import { ApiError } from "./core";

export const ROLES = ["admin", "planner", "supervisor", "technician", "requester"] as const;
export type Role = (typeof ROLES)[number];

export const PERMISSIONS = [
  "asset.read",
  "asset.write",
  "asset.meter",
  "request.read",
  "request.create",
  "request.screen",
  "wo.read",
  "wo.create",
  "wo.plan",
  "wo.approve",
  "wo.execute",
  "wo.close",
  "wo.comment",
  "safety.permit",
  "inventory.read",
  "inventory.issue",
  "inventory.manage",
  "pm.manage",
  "signal.read",
  "signal.ingest",
  "event.assess",
  "agent.read",
  "agent.decide",
  "agent.kill",
  "audit.read",
  "admin.manage",
  "job.run",
  "ot.write",
] as const;
export type Permission = (typeof PERMISSIONS)[number];

// ot.write exists only so that it can never be granted: OT is read-only (CON-001).
const ADMIN = PERMISSIONS.filter((p) => p !== "ot.write");

export const ROLE_PERMS: Record<Role, readonly Permission[]> = {
  admin: ADMIN,
  planner: [
    "asset.read", "asset.write", "asset.meter", "request.read", "request.create", "request.screen",
    "wo.read", "wo.create", "wo.plan", "wo.comment", "inventory.read", "inventory.manage", "pm.manage",
    "signal.read", "event.assess", "agent.read", "job.run",
  ],
  supervisor: [
    "asset.read", "asset.meter", "request.read", "request.create", "request.screen", "wo.read", "wo.create",
    "wo.plan", "wo.approve", "wo.execute", "wo.close", "wo.comment", "safety.permit", "inventory.read",
    "inventory.issue", "signal.read", "event.assess", "agent.read", "agent.decide", "agent.kill", "audit.read",
  ],
  technician: [
    "asset.read", "asset.meter", "request.create", "request.read", "wo.read", "wo.execute", "wo.comment",
    "inventory.read", "inventory.issue", "signal.read", "agent.read",
  ],
  requester: ["asset.read", "request.create", "request.read", "wo.read"],
};

export const can = (role: Role, perm: Permission) => ROLE_PERMS[role]?.includes(perm) ?? false;

export function assertCan(role: Role, perm: Permission) {
  if (!can(role, perm)) throw new ApiError(403, "forbidden", `Role '${role}' lacks permission '${perm}'.`);
}

// Declared permission per API endpoint (x-permissions). Undeclared endpoints fail closed.
export const ENDPOINTS = {
  "assets.list": "asset.read",
  "wo.list": "wo.read",
  "wo.create": "wo.create",
  "wo.get": "wo.read",
  "wo.transition": "wo.read", // per-action permission enforced by the state machine
  "inventory.issue": "inventory.issue",
  "signals.ingest": "signal.ingest",
  "sim.tick": "job.run",
  "ot.probe": "signal.read",
  "audit.verify": "audit.read",
  "search": "asset.read",
  "chat": "agent.read",
  "gateway.call": "agent.read",
  "proposal.decide": "agent.decide",
  "pm.generate": "pm.manage",
  "jobs.run": "job.run",
  "kpis.get": "wo.read",
} as const satisfies Record<string, Permission>;
export type EndpointKey = keyof typeof ENDPOINTS;
