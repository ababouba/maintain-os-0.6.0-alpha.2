import { runJob } from "@/server/jobs";
import { run, str } from "@/server/http";

export const dynamic = "force-dynamic";

export async function POST(req: Request) {
  return run("jobs.run", req, async ({ ctx, body }) => runJob(ctx, str(body.job, "job")));
}
