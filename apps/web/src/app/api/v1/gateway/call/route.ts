import { callTool } from "@/server/agents";
import { run, str } from "@/server/http";

export const dynamic = "force-dynamic";

// Tool gateway entry point for (external or internal) agents. Policy, kill switch and audit apply.
export async function POST(req: Request) {
  return run("gateway.call", req, async ({ ctx, body }) => {
    const r = await callTool(
      ctx,
      str(body.agentId, "agentId"),
      str(body.tool, "tool"),
      (body.input && typeof body.input === "object" ? body.input : {}) as Record<string, unknown>,
      { dryRun: body.dryRun === true },
    );
    return Response.json(r, { status: r.outcome === "denied" ? 403 : 200 });
  });
}
