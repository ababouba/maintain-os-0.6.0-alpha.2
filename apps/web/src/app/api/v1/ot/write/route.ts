import { db } from "@/db";
import { ApiError } from "@/server/core";
import { run } from "@/server/http";
import { audit } from "@/server/kernel";

export const dynamic = "force-dynamic";

// Write-attempt probe: OT is read-only (CON-001). Every attempt is refused and audited.
export async function POST(req: Request) {
  return run("ot.probe", req, async ({ ctx, body }) => {
    await db.transaction((tx) =>
      audit(tx, ctx, {
        actorId: ctx.user.id, action: "ot.write_attempt.refused", entityType: "ot", entityId: String(body.tag ?? "unknown"),
        payload: { tag: String(body.tag ?? "unknown"), value: String(body.value ?? "") },
      }),
    );
    throw new ApiError(403, "ot-read-only", "The platform has no write path to plant control systems. Attempt refused and audited.");
  });
}
