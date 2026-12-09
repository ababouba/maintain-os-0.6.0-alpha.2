import { and, desc, eq } from "drizzle-orm";
import { db } from "@/db";
import { assets, workOrders } from "@/db/schema";
import { run, num, str } from "@/server/http";
import { createWorkOrder } from "@/server/workorders";

export const dynamic = "force-dynamic";

export async function GET(req: Request) {
  return run("wo.list", req, async ({ ctx }) => {
    const status = new URL(req.url).searchParams.get("status");
    const rows = await db
      .select({ id: workOrders.id, number: workOrders.number, title: workOrders.title, status: workOrders.status, type: workOrders.type, priority: workOrders.priority, dueAt: workOrders.dueAt, version: workOrders.version, assetCode: assets.code })
      .from(workOrders)
      .innerJoin(assets, eq(assets.id, workOrders.assetId))
      .where(and(eq(workOrders.tenantId, ctx.tenantId), status ? eq(workOrders.status, status) : undefined))
      .orderBy(desc(workOrders.createdAt))
      .limit(100);
    return { items: rows };
  });
}

export async function POST(req: Request) {
  return run(
    "wo.create",
    req,
    async ({ ctx, body }) => {
      const wo = await createWorkOrder(ctx, {
        assetId: str(body.assetId, "assetId"),
        title: str(body.title, "title"),
        description: typeof body.description === "string" ? body.description : null,
        type: typeof body.type === "string" ? body.type : "corrective",
        priority: body.priority === undefined ? 3 : num(body.priority, "priority"),
        permitRequired: body.permitRequired === true,
      });
      return Response.json(wo, { status: 201, headers: { etag: `"${wo.id}-v${wo.version}"`, location: `/api/v1/work-orders/${wo.id}` } });
    },
    { idempotent: true },
  );
}
