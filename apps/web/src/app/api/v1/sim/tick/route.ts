import { run } from "@/server/http";
import { setScenario, tickSimulator } from "@/server/signals";

export const dynamic = "force-dynamic";

export async function POST(req: Request) {
  return run("sim.tick", req, async ({ ctx, body }) => {
    if (typeof body.scenario === "string") await setScenario(ctx, body.scenario);
    return tickSimulator(ctx, Number(body.count ?? 5));
  });
}
