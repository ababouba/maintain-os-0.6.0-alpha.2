import { and, eq, isNull, lt } from "drizzle-orm";
import { db } from "@/db";
import { jobRuns, notifications, outboxEvents, users } from "@/db/schema";
import { assertCan } from "./authz";
import { ApiError, type Ctx } from "./core";
import { audit } from "./kernel";
import { notifyRoles } from "./notify";
import { generatePm } from "./pm";
import { tickSimulator } from "./signals";

export const JOBS = ["pm.generate", "escalations.run", "outbox.relay", "sim.tick"] as const;

async function escalations(ctx: Ctx) {
  const due = await db
    .select()
    .from(notifications)
    .where(and(eq(notifications.tenantId, ctx.tenantId), eq(notifications.ackRequired, true), isNull(notifications.ackAt), eq(notifications.escalated, false), lt(notifications.escalateAt, new Date())));
  for (const n of due) {
    await db.transaction(async (tx) => {
      await tx.update(notifications).set({ escalated: true }).where(eq(notifications.id, n.id));
      const [u] = await tx.select().from(users).where(eq(users.id, n.userId));
      await notifyRoles(tx, ctx.tenantId, ["admin"], { title: `Escalation: ${n.title}`, body: `Not acknowledged by ${u?.name ?? "user"}`, href: n.href ?? undefined });
      await audit(tx, ctx, { actorType: "system", actorId: "scheduler", action: "notification.escalated", entityType: "notification", entityId: n.id });
    });
  }
  return { escalated: due.length };
}

async function relay(ctx: Ctx) {
  const rows = await db.select().from(outboxEvents).where(and(eq(outboxEvents.tenantId, ctx.tenantId), isNull(outboxEvents.publishedAt)));
  // At-least-once delivery to subscribers would happen here (CloudEvents envelope); consumers are idempotent.
  for (const r of rows) await db.update(outboxEvents).set({ publishedAt: new Date() }).where(eq(outboxEvents.id, r.id));
  return { published: rows.length };
}

/** Postgres-backed job execution with visible history (ADR-0010). */
export async function runJob(ctx: Ctx, name: string) {
  assertCan(ctx.user.role, "job.run");
  if (!(JOBS as readonly string[]).includes(name)) throw new ApiError(422, "validation", "Unknown job.");
  const [run] = await db.insert(jobRuns).values({ tenantId: ctx.tenantId, name }).returning();
  try {
    let result: Record<string, unknown>;
    if (name === "pm.generate") result = await generatePm(ctx);
    else if (name === "escalations.run") result = await escalations(ctx);
    else if (name === "outbox.relay") result = await relay(ctx);
    else result = await tickSimulator(ctx, 5);
    await db.update(jobRuns).set({ status: "succeeded", result, finishedAt: new Date() }).where(eq(jobRuns.id, run.id));
    return result;
  } catch (e) {
    await db.update(jobRuns).set({ status: "failed", result: { error: e instanceof Error ? e.message : "error" }, finishedAt: new Date() }).where(eq(jobRuns.id, run.id));
    throw e;
  }
}
