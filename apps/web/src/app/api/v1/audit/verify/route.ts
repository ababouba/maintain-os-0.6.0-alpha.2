import { run } from "@/server/http";
import { verifyChain } from "@/server/kernel";

export const dynamic = "force-dynamic";

export async function GET(req: Request) {
  return run("audit.verify", req, async ({ ctx }) => verifyChain(ctx.tenantId));
}
