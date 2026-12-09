import { run } from "@/server/http";
import { computeKpis } from "@/server/kpi";

export const dynamic = "force-dynamic";

export async function GET(req: Request) {
  return run("kpis.get", req, async ({ ctx }) => computeKpis(ctx.tenantId));
}
