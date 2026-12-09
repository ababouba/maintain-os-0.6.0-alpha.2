import { issueStock } from "@/server/inventory";
import { num, run, str } from "@/server/http";

export const dynamic = "force-dynamic";

export async function POST(req: Request) {
  return run(
    "inventory.issue",
    req,
    async ({ ctx, body }) =>
      issueStock(ctx, {
        itemId: str(body.itemId, "itemId"),
        qty: num(body.qty, "qty"),
        workOrderId: typeof body.workOrderId === "string" ? body.workOrderId : null,
        idempotencyKey: req.headers.get("idempotency-key"),
      }),
    { idempotent: true },
  );
}
