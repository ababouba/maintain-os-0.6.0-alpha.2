import { ApiError } from "@/server/core";
import { run, str } from "@/server/http";
import { transitionWo } from "@/server/workorders";

export const dynamic = "force-dynamic";

export async function POST(req: Request, route: { params: Promise<{ id: string }> }) {
  const { id } = await route.params;
  return run(
    "wo.transition",
    req,
    async ({ ctx, body }) => {
      if (!/^[0-9a-f-]{36}$/i.test(id)) throw new ApiError(404, "not-found", "Work order not found.");
      const ifMatch = req.headers.get("if-match");
      let expectedVersion: number | undefined;
      if (ifMatch) {
        const m = ifMatch.match(/-v(\d+)"?$/);
        if (!m) throw new ApiError(400, "invalid-if-match", "If-Match must be an ETag returned by this API.");
        expectedVersion = Number(m[1]);
      }
      const s = (k: string) => (typeof body[k] === "string" ? (body[k] as string) : undefined);
      const wo = await transitionWo(ctx, id, str(body.action, "action"), {
        expectedVersion,
        scheduledStart: s("scheduledStart"),
        failureMode: s("failureMode"),
        failureCause: s("failureCause"),
        remedy: s("remedy"),
        notes: s("notes"),
        emergencyReason: s("emergencyReason"),
      });
      return Response.json(wo, { headers: { etag: `"${wo.id}-v${wo.version}"` } });
    },
    { idempotent: true },
  );
}
