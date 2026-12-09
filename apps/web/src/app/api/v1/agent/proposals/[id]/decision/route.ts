import { decideProposal } from "@/server/agents";
import { ApiError } from "@/server/core";
import { run } from "@/server/http";

export const dynamic = "force-dynamic";

// Humans approve or reject agent proposals; execution re-checks policy, kill switch and permissions.
export async function POST(req: Request, route: { params: Promise<{ id: string }> }) {
  const { id } = await route.params;
  return run(
    "proposal.decide",
    req,
    async ({ ctx, body }) => {
      if (!/^[0-9a-f-]{36}$/i.test(id)) throw new ApiError(404, "not-found", "Proposal not found.");
      if (body.decision !== "approve" && body.decision !== "reject") throw new ApiError(422, "validation", "decision must be 'approve' or 'reject'.");
      return decideProposal(ctx, id, body.decision === "approve");
    },
    { idempotent: true },
  );
}
