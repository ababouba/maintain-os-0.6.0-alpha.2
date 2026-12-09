import { and, eq } from "drizzle-orm";
import { db } from "@/db";
import { assets, workRequests } from "@/db/schema";
import { assertCan } from "./authz";
import { ApiError, type Ctx } from "./core";
import { audit, nextNumber } from "./kernel";
import { notifyRoles, notifyUsers } from "./notify";
import { SLA_HOURS } from "./workflow";
import { createWorkOrderTx } from "./workorders";

export async function createRequest(ctx: Ctx, p: { assetId?: string | null; title: string; description?: string; priority: number }) {
  assertCan(ctx.user.role, "request.create");
  if (p.title.trim().length < 3) throw new ApiError(422, "validation", "Title must be at least 3 characters.");
  if (![1, 2, 3, 4].includes(p.priority)) throw new ApiError(422, "validation", "Priority must be 1-4.");
  await db.transaction(async (tx) => {
    if (p.assetId) {
      const [a] = await tx.select({ id: assets.id }).from(assets).where(and(eq(assets.id, p.assetId), eq(assets.tenantId, ctx.tenantId)));
      if (!a) throw new ApiError(404, "asset-not-found", "Asset not found.");
    }
    const number = await nextNumber(tx, ctx.tenantId, "req", "REQ");
    const [r] = await tx
      .insert(workRequests)
      .values({
        tenantId: ctx.tenantId, number, assetId: p.assetId || null, title: p.title.trim(), description: p.description || null,
        priority: p.priority, requesterId: ctx.user.id, slaDueAt: new Date(Date.now() + SLA_HOURS[p.priority] * 3_600_000),
      })
      .returning();
    await audit(tx, ctx, { actorId: ctx.user.id, action: "request.created", entityType: "work_request", entityId: r.id, payload: { number } });
    await notifyRoles(tx, ctx.tenantId, ["planner", "supervisor"], { title: `New request ${number}`, body: r.title, href: "/requests" });
  });
}

export async function screenRequest(ctx: Ctx, id: string, action: "convert" | "reject" | "duplicate", p: { feedback?: string; duplicateNumber?: string }) {
  assertCan(ctx.user.role, "request.screen");
  await db.transaction(async (tx) => {
    const [r] = await tx.select().from(workRequests).where(and(eq(workRequests.id, id), eq(workRequests.tenantId, ctx.tenantId))).for("update");
    if (!r) throw new ApiError(404, "not-found", "Request not found.");
    if (r.status !== "new") throw new ApiError(409, "already-screened", "Request was already screened.");
    let patch: Partial<typeof workRequests.$inferInsert>;
    if (action === "convert") {
      if (!r.assetId) throw new ApiError(422, "asset-required", "Link an asset before converting the request.");
      const wo = await createWorkOrderTx(tx, ctx, { assetId: r.assetId, title: r.title, description: r.description, priority: r.priority, requestId: r.id });
      patch = { status: "converted", workOrderId: wo.id, feedback: p.feedback || `Converted to ${wo.number}` };
    } else if (action === "duplicate") {
      const [d] = await tx.select().from(workRequests).where(and(eq(workRequests.tenantId, ctx.tenantId), eq(workRequests.number, (p.duplicateNumber ?? "").trim().toUpperCase())));
      if (!d || d.id === r.id) throw new ApiError(422, "duplicate-target", "Enter the number of another existing request.");
      patch = { status: "duplicate", duplicateOfId: d.id, feedback: p.feedback || `Linked to ${d.number}` };
    } else {
      if (!p.feedback?.trim()) throw new ApiError(422, "feedback-required", "Feedback to the requester is required when rejecting.");
      patch = { status: "rejected", feedback: p.feedback.trim() };
    }
    await tx.update(workRequests).set(patch).where(eq(workRequests.id, id));
    await audit(tx, ctx, { actorId: ctx.user.id, action: `request.${action}`, entityType: "work_request", entityId: id, payload: { number: r.number } });
    if (r.requesterId) await notifyUsers(tx, ctx.tenantId, [r.requesterId], { title: `${r.number}: ${patch.status}`, body: String(patch.feedback ?? ""), href: "/requests" });
  });
}
