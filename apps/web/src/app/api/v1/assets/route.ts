import { eq } from "drizzle-orm";
import { db } from "@/db";
import { assets } from "@/db/schema";
import { run } from "@/server/http";

export const dynamic = "force-dynamic";

export async function GET(req: Request) {
  return run("assets.list", req, async ({ ctx }) => ({
    items: await db.select().from(assets).where(eq(assets.tenantId, ctx.tenantId)).orderBy(assets.code),
  }));
}
