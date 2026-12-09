import { and, eq, or, ilike } from "drizzle-orm";
import { db } from "@/db";
import { assets, inventoryItems, workOrders } from "@/db/schema";
import { run } from "@/server/http";

export const dynamic = "force-dynamic";

export async function GET(req: Request) {
  return run("search", req, async ({ ctx }) => {
    const q = (new URL(req.url).searchParams.get("q") ?? "").trim().slice(0, 60);
    if (q.length < 1) return { results: [] };
    const like = `%${q.replace(/[%_]/g, "")}%`;
    const [a, w, i] = await Promise.all([
      db.select().from(assets).where(and(eq(assets.tenantId, ctx.tenantId), or(ilike(assets.code, like), ilike(assets.name, like)))).limit(5),
      db.select().from(workOrders).where(and(eq(workOrders.tenantId, ctx.tenantId), or(ilike(workOrders.number, like), ilike(workOrders.title, like)))).limit(5),
      db.select().from(inventoryItems).where(and(eq(inventoryItems.tenantId, ctx.tenantId), or(ilike(inventoryItems.sku, like), ilike(inventoryItems.name, like)))).limit(5),
    ]);
    return {
      results: [
        ...a.map((x) => ({ kind: "asset", label: `${x.code} – ${x.name}`, href: `/assets/${x.id}` })),
        ...w.map((x) => ({ kind: "work_order", label: `${x.number} – ${x.title}`, href: `/work-orders/${x.id}` })),
        ...i.map((x) => ({ kind: "item", label: `${x.sku} – ${x.name}`, href: "/inventory" })),
      ],
    };
  });
}
