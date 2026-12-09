import { concierge } from "@/server/concierge";
import { run, str } from "@/server/http";

export const dynamic = "force-dynamic";

export async function POST(req: Request) {
  return run("chat", req, async ({ ctx, body }) => concierge(ctx, str(body.message, "message")));
}
