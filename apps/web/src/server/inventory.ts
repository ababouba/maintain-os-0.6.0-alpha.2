import { and, eq } from "drizzle-orm";
import { db } from "@/db";
import { inventoryItems, stock, stockMovements, workOrders } from "@/db/schema";
import { assertCan } from "./authz";
import { ApiError, type Ctx } from "./core";
import { audit, emit } from "./kernel";

export async function issueStock(
  ctx: Ctx,
  p: { itemId: string; qty: number; workOrderId?: string | null; idempotencyKey?: string | null },
) {
  assertCan(ctx.user.role, "inventory.issue");
  if (!(p.qty > 0)) throw new ApiError(422, "validation", "Quantity must be positive.");
  return db.transaction(async (tx) => {
    if (p.idempotencyKey) {
      const [dup] = await tx
        .select({ id: stockMovements.id })
        .from(stockMovements)
        .where(and(eq(stockMovements.tenantId, ctx.tenantId), eq(stockMovements.idempotencyKey, p.idempotencyKey)));
      if (dup) return { movementId: dup.id, replayed: true };
    }
    if (p.workOrderId) {
      const [wo] = await tx.select().from(workOrders).where(and(eq(workOrders.id, p.workOrderId), eq(workOrders.tenantId, ctx.tenantId)));
      if (!wo) throw new ApiError(404, "not-found", "Work order not found.");
      if (!["in_progress", "on_hold"].includes(wo.status)) {
        throw new ApiError(409, "wo-not-active", "Parts can only be issued to work in progress.");
      }
    }
    const [row] = await tx.select().from(stock).where(and(eq(stock.tenantId, ctx.tenantId), eq(stock.itemId, p.itemId))).for("update");
    if (!row) throw new ApiError(404, "no-stock", "Item has no stock record.");
    const available = row.onHand - row.reserved;
    if (p.qty > available) {
      const subs = await tx.select().from(inventoryItems).where(and(eq(inventoryItems.tenantId, ctx.tenantId), eq(inventoryItems.substituteOf, p.itemId)));
      let hint = "";
      for (const s of subs) {
        const [ss] = await tx.select().from(stock).where(eq(stock.itemId, s.id));
        if (ss && ss.onHand - ss.reserved >= p.qty) hint = ` Approved substitute available: ${s.sku}.`;
      }
      throw new ApiError(409, "insufficient-stock", `Only ${available} available.${hint}`);
    }
    await tx.update(stock).set({ onHand: row.onHand - p.qty }).where(eq(stock.id, row.id));
    const [m] = await tx
      .insert(stockMovements)
      .values({
        tenantId: ctx.tenantId, itemId: p.itemId, storeroomId: row.storeroomId, type: "issue", qty: p.qty,
        workOrderId: p.workOrderId ?? null, idempotencyKey: p.idempotencyKey ?? null, actorId: ctx.user.id,
      })
      .returning();
    await audit(tx, ctx, { actorId: ctx.user.id, action: "inventory.issued", entityType: "inventory_item", entityId: p.itemId, payload: { qty: p.qty, workOrderId: p.workOrderId ?? null } });
    await emit(tx, ctx.tenantId, "cmms.inventory.issued", { itemId: p.itemId, qty: p.qty });
    return { movementId: m.id, replayed: false };
  });
}

export async function receiveStock(ctx: Ctx, p: { itemId: string; qty: number }) {
  assertCan(ctx.user.role, "inventory.manage");
  if (!(p.qty > 0)) throw new ApiError(422, "validation", "Quantity must be positive.");
  await db.transaction(async (tx) => {
    const [row] = await tx.select().from(stock).where(and(eq(stock.tenantId, ctx.tenantId), eq(stock.itemId, p.itemId))).for("update");
    if (!row) throw new ApiError(404, "no-stock", "Item has no stock record.");
    await tx.update(stock).set({ onHand: row.onHand + p.qty }).where(eq(stock.id, row.id));
    await tx.insert(stockMovements).values({ tenantId: ctx.tenantId, itemId: p.itemId, storeroomId: row.storeroomId, type: "receipt", qty: p.qty, actorId: ctx.user.id });
    await audit(tx, ctx, { actorId: ctx.user.id, action: "inventory.received", entityType: "inventory_item", entityId: p.itemId, payload: { qty: p.qty } });
  });
}
