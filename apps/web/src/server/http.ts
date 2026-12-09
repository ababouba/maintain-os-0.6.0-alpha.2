import { and, eq } from "drizzle-orm";
import { db } from "@/db";
import { idempotencyKeys } from "@/db/schema";
import { assertCan, ENDPOINTS, type EndpointKey } from "./authz";
import { ApiError, type Ctx } from "./core";
import { getCtx, parseTrace } from "./ctx";
import { sha256 } from "./kernel";

const TITLES: Record<number, string> = {
  400: "Bad request", 403: "Forbidden", 404: "Not found", 409: "Conflict", 412: "Precondition failed",
  422: "Unprocessable request", 429: "Too many requests", 500: "Internal error",
};

/** RFC 9457 problem details with a stable machine-readable code and the trace id. */
export function problem(status: number, code: string, detail: string, traceId: string) {
  return new Response(
    JSON.stringify({ type: `urn:maintain-os:error:${code}`, title: TITLES[status] ?? "Error", status, code, detail, traceId }),
    { status, headers: { "content-type": "application/problem+json", "x-trace-id": traceId } },
  );
}

type Handler = (a: { ctx: Ctx; body: Record<string, unknown>; req: Request }) => Promise<unknown>;

export async function run(key: EndpointKey, req: Request, handler: Handler, opts: { idempotent?: boolean } = {}) {
  const traceId = parseTrace(req.headers.get("traceparent"));
  try {
    const need = ENDPOINTS[key];
    if (!need) throw new ApiError(500, "endpoint-undeclared", `Endpoint ${key} has no declared permission.`);
    const ctx = await getCtx(traceId);
    assertCan(ctx.user.role, need);

    let raw = "";
    let body: Record<string, unknown> = {};
    if (req.method !== "GET" && req.method !== "HEAD") {
      raw = await req.text();
      if (raw) {
        try {
          body = JSON.parse(raw);
        } catch {
          throw new ApiError(400, "invalid-json", "Request body is not valid JSON.");
        }
      }
    }

    const idemKey = opts.idempotent ? req.headers.get("idempotency-key") : null;
    const reqHash = sha256(`${req.method}|${new URL(req.url).pathname}|${raw}`);
    if (idemKey) {
      const [ex] = await db
        .select()
        .from(idempotencyKeys)
        .where(and(eq(idempotencyKeys.tenantId, ctx.tenantId), eq(idempotencyKeys.key, idemKey)))
        .limit(1);
      if (ex) {
        if (ex.requestHash !== reqHash) {
          throw new ApiError(422, "idempotency-key-reuse", "Idempotency-Key was already used with a different request.");
        }
        return new Response(ex.body, {
          status: ex.status,
          headers: { "content-type": "application/json", "idempotent-replayed": "true", "x-trace-id": traceId },
        });
      }
    }

    const out = await handler({ ctx, body, req });
    const res = out instanceof Response ? out : Response.json(out, { headers: { "x-trace-id": traceId } });
    if (idemKey && res.status < 500) {
      await db
        .insert(idempotencyKeys)
        .values({ tenantId: ctx.tenantId, key: idemKey, requestHash: reqHash, status: res.status, body: await res.clone().text() })
        .onConflictDoNothing();
    }
    return res;
  } catch (e) {
    if (e instanceof ApiError) return problem(e.status, e.code, e.message, traceId);
    console.error("[api]", traceId, e);
    return problem(500, "internal", "Unexpected error.", traceId);
  }
}

export const str = (v: unknown, name: string, required = true): string => {
  if (typeof v === "string" && v.trim()) return v.trim();
  if (required) throw new ApiError(422, "validation", `Field '${name}' is required.`);
  return "";
};
export const num = (v: unknown, name: string): number => {
  const n = typeof v === "string" ? Number(v) : v;
  if (typeof n !== "number" || !Number.isFinite(n)) throw new ApiError(422, "validation", `Field '${name}' must be a finite number.`);
  return n;
};
