import { and, eq } from "drizzle-orm";
import { db } from "@/db";
import { workOrders } from "@/db/schema";
import { ApiError } from "@/server/core";
import { run } from "@/server/http";

export const dynamic = "force-dynamic";

export async function GET(req: Request, route: { params: Promise<{ id: string }> }) {
  const { id } = await route.params;
  return run("wo.get", req, async ({ ctx }) => {
    if (!/^[0-9a-f-]{36}$/i.test(id)) throw new ApiError(404, "not-found", "Work order not found.");
    const [wo] = await db.select().from(workOrders).where(and(eq(workOrders.id, id), eq(workOrders.tenantId, ctx.tenantId)));
    if (!wo) throw new ApiError(404, "not-found", "Work order not found.");
    const etag = `"${wo.id}-v${wo.version}"`;
    if (req.headers.get("if-none-match") === etag) return new Response(null, { status: 304, headers: { etag } });
    return Response.json(wo, { headers: { etag } });
  });
}
