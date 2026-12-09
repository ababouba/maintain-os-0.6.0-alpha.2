import { and, eq } from "drizzle-orm";
import { db } from "@/db";
import { assets, comments, failureCodes, meters, pmPlans, woLabor, workOrders } from "@/db/schema";
import { assertCan, can } from "./authz";
import { ApiError, type Ctx, type Tx } from "./core";
import { audit, emit, nextNumber } from "./kernel";
import { notifyRoles, notifyUsers } from "./notify";
import { findTransition, SLA_HOURS, WO_TYPES, type WoStatus } from "./workflow";

export type WoRow = typeof workOrders.$inferSelect;

export type CreateWoInput = {
  assetId: string;
  title: string;
  description?: string | null;
  type?: string;
  priority?: number;
  permitRequired?: boolean;
  assignedTo?: string | null;
  dueAt?: Date | null;
  requestId?: string | null;
  sourceEventId?: string | null;
  pmPlanId?: string | null;
  status?: WoStatus;
  createdBy?: string | null;
  actor?: { type: "user" | "agent" | "system"; id: string };
};

export async function createWorkOrderTx(tx: Tx, ctx: Ctx, input: CreateWoInput): Promise<WoRow> {
  const title = input.title?.trim();
  if (!title || title.length < 3) throw new ApiError(422, "validation", "Title must be at least 3 characters.");
  const type = input.type ?? "corrective";
  if (!(WO_TYPES as readonly string[]).includes(type)) throw new ApiError(422, "validation", `Unknown work order type '${type}'.`);
  const priority = input.priority ?? 3;
  if (![1, 2, 3, 4].includes(priority)) throw new ApiError(422, "validation", "Priority must be 1-4.");
  const [asset] = await tx.select({ id: assets.id }).from(assets).where(and(eq(assets.id, input.assetId), eq(assets.tenantId, ctx.tenantId)));
  if (!asset) throw new ApiError(404, "asset-not-found", "Asset not found.");

  const number = await nextNumber(tx, ctx.tenantId, "wo", "WO");
  const [wo] = await tx
    .insert(workOrders)
    .values({
      tenantId: ctx.tenantId, number, assetId: input.assetId, title, description: input.description ?? null, type, priority,
      status: input.status ?? "draft", permitRequired: !!input.permitRequired, assignedTo: input.assignedTo ?? null,
      dueAt: input.dueAt === undefined ? new Date(Date.now() + SLA_HOURS[priority] * 3_600_000) : input.dueAt,
      requestId: input.requestId ?? null, sourceEventId: input.sourceEventId ?? null, pmPlanId: input.pmPlanId ?? null,
      createdBy: input.createdBy === undefined ? ctx.user.id : input.createdBy,
    })
    .returning();
  const actor = input.actor ?? { type: "user" as const, id: ctx.user.id };
  await audit(tx, ctx, { actorId: actor.id, actorType: actor.type, action: "work_order.created", entityType: "work_order", entityId: wo.id, payload: { number, type, priority, assetId: wo.assetId } });
  await emit(tx, ctx.tenantId, "cmms.work_order.created", { id: wo.id, number });
  await notifyRoles(tx, ctx.tenantId, ["planner"], { title: `${number}: ${title}`, body: "New work order", href: `/work-orders/${wo.id}` });
  return wo;
}

export const createWorkOrder = (ctx: Ctx, input: CreateWoInput) => {
  assertCan(ctx.user.role, "wo.create");
  return db.transaction((tx) => createWorkOrderTx(tx, ctx, input));
};

export type TransitionInput = {
  expectedVersion?: number;
  scheduledStart?: string;
  failureMode?: string;
  failureCause?: string;
  remedy?: string;
  notes?: string;
  emergencyReason?: string;
};

export async function transitionWo(ctx: Ctx, id: string, action: string, input: TransitionInput = {}): Promise<WoRow> {
  return db.transaction(async (tx) => {
    const [wo] = await tx.select().from(workOrders).where(and(eq(workOrders.id, id), eq(workOrders.tenantId, ctx.tenantId))).for("update");
    if (!wo) throw new ApiError(404, "not-found", "Work order not found.");
    if (input.expectedVersion !== undefined && input.expectedVersion !== wo.version) {
      throw new ApiError(412, "version-conflict", `Work order changed since you loaded it (current version ${wo.version}).`);
    }
    const def = findTransition(wo.status as WoStatus, action);
    if (!def) throw new ApiError(409, "invalid-transition", `Action '${action}' is not allowed from status '${wo.status}'.`);
    assertCan(ctx.user.role, def.perm);
    if (ctx.user.role === "technician" && wo.assignedTo && wo.assignedTo !== ctx.user.id) {
      throw new ApiError(403, "not-assignee", "Only the assigned technician can execute this order.");
    }

    const [asset] = await tx.select().from(assets).where(eq(assets.id, wo.assetId));
    const now = new Date();
    const patch: Partial<typeof workOrders.$inferInsert> = { status: def.to };

    const permitGate = () => {
      if (wo.permitRequired && wo.permitStatus !== "issued") {
        throw new ApiError(409, "permit-not-issued", "A permit to work must be issued before this job can start.");
      }
    };

    switch (action) {
      case "approve":
        if (wo.createdBy === ctx.user.id && ctx.user.role !== "admin") {
          throw new ApiError(403, "sod-violation", "Segregation of duties: you cannot approve a work order you created.");
        }
        break;
      case "schedule": {
        const d = input.scheduledStart ? new Date(input.scheduledStart) : null;
        if (!d || Number.isNaN(d.getTime())) throw new ApiError(422, "validation", "A valid scheduled start is required.");
        patch.scheduledStart = d;
        break;
      }
      case "start":
        permitGate();
        patch.startedAt = wo.startedAt ?? now;
        if (!wo.assignedTo && ctx.user.role === "technician") patch.assignedTo = ctx.user.id;
        break;
      case "emergency_start":
        if (wo.type !== "emergency") throw new ApiError(409, "not-emergency", "Only emergency work orders can use the fast path.");
        if (!input.emergencyReason || input.emergencyReason.trim().length < 5) {
          throw new ApiError(422, "validation", "An emergency reason is required.");
        }
        permitGate();
        patch.startedAt = now;
        patch.emergencyReason = input.emergencyReason.trim();
        await tx.update(assets).set({ status: "down", updatedAt: now }).where(eq(assets.id, wo.assetId));
        break;
      case "complete": {
        if (!input.notes || input.notes.trim().length < 3) throw new ApiError(422, "validation", "Completion notes are required.");
        if (wo.permitRequired && wo.permitStatus !== "closed") {
          throw new ApiError(409, "permit-not-closed", "Close the permit to work before completing the job.");
        }
        if (["corrective", "emergency", "condition"].includes(wo.type)) {
          const codes = await tx.select().from(failureCodes).where(eq(failureCodes.tenantId, ctx.tenantId));
          const check = (kind: string, code?: string) => {
            const c = codes.find((x) => x.kind === kind && x.code === code);
            if (!code || !c) throw new ApiError(422, "failure-code-required", `A valid failure ${kind} code is required.`);
            if (c.classCode && c.classCode !== asset.classCode) {
              throw new ApiError(422, "failure-code-class-mismatch", `Code '${code}' is not valid for asset class ${asset.classCode}.`);
            }
          };
          check("mode", input.failureMode);
          check("cause", input.failureCause);
          check("remedy", input.remedy);
          patch.failureMode = input.failureMode;
          patch.failureCause = input.failureCause;
          patch.remedy = input.remedy;
        }
        patch.completedAt = now;
        patch.completedBy = ctx.user.id;
        patch.completionNotes = input.notes.trim();
        // Return to service
        await tx.update(assets).set({ status: "operating", updatedAt: now }).where(eq(assets.id, wo.assetId));
        if (wo.pmPlanId) {
          const [plan] = await tx.select().from(pmPlans).where(eq(pmPlans.id, wo.pmPlanId));
          if (plan) {
            let cum = plan.lastMeterValue;
            if (plan.meterId) {
              const [m] = await tx.select().from(meters).where(eq(meters.id, plan.meterId));
              if (m) cum = m.cumulative;
            }
            await tx.update(pmPlans).set({ lastDoneAt: now, lastMeterValue: cum }).where(eq(pmPlans.id, plan.id));
          }
        }
        break;
      }
      case "close":
        if (wo.completedBy === ctx.user.id && ctx.user.role !== "admin") {
          throw new ApiError(403, "sod-violation", "Segregation of duties: someone else must close this order.");
        }
        patch.closedAt = now;
        break;
    }

    const [updated] = await tx
      .update(workOrders)
      .set({ ...patch, version: wo.version + 1, updatedAt: now })
      .where(eq(workOrders.id, wo.id))
      .returning();
    await audit(tx, ctx, { actorId: ctx.user.id, action: `work_order.${action}`, entityType: "work_order", entityId: wo.id, payload: { from: wo.status, to: def.to, number: wo.number } });
    await emit(tx, ctx.tenantId, `cmms.work_order.${action}`, { id: wo.id, number: wo.number, status: def.to });

    if (action === "approve" && wo.assignedTo) {
      await notifyUsers(tx, ctx.tenantId, [wo.assignedTo], { title: `${wo.number} approved`, body: wo.title, href: `/work-orders/${wo.id}` });
    }
    if (action === "complete") {
      await notifyRoles(tx, ctx.tenantId, ["supervisor"], { title: `${wo.number} ready to close`, body: wo.title, href: `/work-orders/${wo.id}` });
    }
    return updated;
  });
}

export async function setPermit(ctx: Ctx, id: string, step: "request" | "issue" | "close") {
  return db.transaction(async (tx) => {
    const [wo] = await tx.select().from(workOrders).where(and(eq(workOrders.id, id), eq(workOrders.tenantId, ctx.tenantId))).for("update");
    if (!wo) throw new ApiError(404, "not-found", "Work order not found.");
    if (!wo.permitRequired) throw new ApiError(409, "permit-not-required", "This work order does not require a permit.");
    const flow = { request: ["none", "requested"], issue: ["requested", "issued"], close: ["issued", "closed"] } as const;
    const [from, to] = flow[step];
    if (wo.permitStatus !== from) throw new ApiError(409, "invalid-permit-state", `Permit is '${wo.permitStatus}', cannot ${step}.`);
    if (step === "request") {
      if (!can(ctx.user.role, "wo.plan") && !can(ctx.user.role, "wo.execute")) assertCan(ctx.user.role, "wo.plan");
    } else {
      assertCan(ctx.user.role, "safety.permit");
    }
    await tx.update(workOrders).set({ permitStatus: to, version: wo.version + 1, updatedAt: new Date() }).where(eq(workOrders.id, id));
    await audit(tx, ctx, { actorId: ctx.user.id, action: `permit.${step}`, entityType: "work_order", entityId: id, payload: { number: wo.number, to } });
    if (step === "request") {
      await notifyRoles(tx, ctx.tenantId, ["supervisor"], { title: `Permit requested for ${wo.number}`, href: `/work-orders/${id}`, ackRequired: true });
    }
  });
}

export async function addLabor(ctx: Ctx, workOrderId: string, hours: number, note?: string) {
  assertCan(ctx.user.role, "wo.execute");
  if (!(hours > 0 && hours <= 24)) throw new ApiError(422, "validation", "Hours must be between 0 and 24.");
  await db.transaction(async (tx) => {
    const [wo] = await tx.select().from(workOrders).where(and(eq(workOrders.id, workOrderId), eq(workOrders.tenantId, ctx.tenantId)));
    if (!wo) throw new ApiError(404, "not-found", "Work order not found.");
    if (!["in_progress", "on_hold", "completed"].includes(wo.status)) {
      throw new ApiError(409, "labor-not-allowed", "Labor can only be confirmed on active or completed orders.");
    }
    await tx.insert(woLabor).values({ tenantId: ctx.tenantId, workOrderId, userId: ctx.user.id, hours, note: note || null });
    await audit(tx, ctx, { actorId: ctx.user.id, action: "work_order.labor_logged", entityType: "work_order", entityId: workOrderId, payload: { hours } });
  });
}

export async function addComment(ctx: Ctx, entityType: string, entityId: string, body: string) {
  assertCan(ctx.user.role, "wo.comment");
  if (!body.trim()) throw new ApiError(422, "validation", "Comment cannot be empty.");
  await db.insert(comments).values({ tenantId: ctx.tenantId, entityType, entityId, authorId: ctx.user.id, body: body.trim() });
}

export async function assignWo(ctx: Ctx, id: string, userId: string | null) {
  assertCan(ctx.user.role, "wo.plan");
  await db.transaction(async (tx) => {
    const [wo] = await tx.select().from(workOrders).where(and(eq(workOrders.id, id), eq(workOrders.tenantId, ctx.tenantId))).for("update");
    if (!wo) throw new ApiError(404, "not-found", "Work order not found.");
    await tx.update(workOrders).set({ assignedTo: userId, version: wo.version + 1, updatedAt: new Date() }).where(eq(workOrders.id, id));
    await audit(tx, ctx, { actorId: ctx.user.id, action: "work_order.assigned", entityType: "work_order", entityId: id, payload: { userId } });
    if (userId) await notifyUsers(tx, ctx.tenantId, [userId], { title: `${wo.number} assigned to you`, body: wo.title, href: `/work-orders/${id}` });
  });
}
