import { num, run, str } from "@/server/http";
import { ingestSample } from "@/server/signals";

export const dynamic = "force-dynamic";

export async function POST(req: Request) {
  return run("signals.ingest", req, async ({ ctx, body }) =>
    ingestSample(ctx, {
      signalId: str(body.signalId, "signalId"),
      ts: body.ts ? new Date(String(body.ts)) : new Date(),
      value: num(body.value, "value"),
      quality: typeof body.quality === "string" ? body.quality : "good",
    }),
  );
}
