import { and, eq, gte } from "drizzle-orm";
import { db } from "@/db";
import { workOrders } from "@/db/schema";
import { OPEN_STATUSES } from "./workflow";

export type Kpi = { id: string; label: string; value: number | null; display: string; definition: string; version: string; pair: string };

const DAY = 86_400_000;
const pct = (n: number | null) => (n === null ? "—" : `${Math.round(n * 100)}%`);

/** Reproducible KPI computation with explicit definition versions and guardrail pairs (REQ-KPI-001..016). */
export async function computeKpis(tenantId: string, now = new Date()) {
  const rows = await db.select().from(workOrders).where(and(eq(workOrders.tenantId, tenantId), gte(workOrders.createdAt, new Date(now.getTime() - 120 * DAY))));
  const all = await db.select({ status: workOrders.status, dueAt: workOrders.dueAt }).from(workOrders).where(eq(workOrders.tenantId, tenantId));

  const open = all.filter((w) => OPEN_STATUSES.includes(w.status as never));
  const overdue = open.filter((w) => w.dueAt && w.dueAt < now);

  const d30 = new Date(now.getTime() - 30 * DAY);
  const pmDue = rows.filter((w) => w.type === "preventive" && w.dueAt && w.dueAt >= d30 && w.dueAt <= now);
  const pmOk = pmDue.filter((w) => w.completedAt && w.completedAt <= w.dueAt!);
  const pmCompliance = pmDue.length ? pmOk.length / pmDue.length : null;

  const d90 = new Date(now.getTime() - 90 * DAY);
  const repairs = rows.filter((w) => ["corrective", "emergency", "condition"].includes(w.type) && w.completedAt && w.startedAt && w.completedAt >= d90);
  const mttr = repairs.length ? repairs.reduce((s, w) => s + (w.completedAt!.getTime() - w.startedAt!.getTime()), 0) / repairs.length / 3_600_000 : null;

  const recent = rows.filter((w) => w.createdAt >= d30);
  const reactive = recent.length ? recent.filter((w) => ["corrective", "emergency", "condition"].includes(w.type)).length / recent.length : null;

  const done = rows.filter((w) => ["corrective", "emergency", "condition"].includes(w.type) && ["completed", "closed"].includes(w.status));
  const dq = done.length ? done.filter((w) => w.failureMode && w.failureCause && w.remedy).length / done.length : null;

  const k = (id: string, label: string, value: number | null, display: string, definition: string, pair: string): Kpi => ({ id, label, value, display, definition, version: "v1", pair });
  return {
    backlog: k("backlog", "Open backlog", open.length, String(open.length), "Work orders not completed, closed or cancelled.", "overdue"),
    overdue: k("overdue", "Overdue", overdue.length, String(overdue.length), "Open work orders with due date in the past.", "backlog"),
    pmCompliance: k("pm_compliance", "PM compliance (30d)", pmCompliance, pct(pmCompliance), "Preventive orders due in last 30 days completed on or before due date.", "reactive"),
    mttr: k("mttr", "MTTR (h)", mttr, mttr === null ? "—" : mttr.toFixed(1), "Mean hours from start to completion for repairs completed in the last 90 days.", "dq"),
    reactive: k("reactive", "Reactive share (30d)", reactive, pct(reactive), "Corrective, emergency and condition orders as a share of orders created in 30 days.", "pm_compliance"),
    dq: k("dq", "Failure-code completeness", dq, pct(dq), "Completed corrective orders carrying mode, cause and remedy codes.", "mttr"),
  };
}
