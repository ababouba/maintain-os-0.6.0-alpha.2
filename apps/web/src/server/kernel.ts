import { createHash } from "node:crypto";
import { and, asc, eq, sql } from "drizzle-orm";
import { db } from "@/db";
import { auditEvents, outboxEvents, sequences } from "@/db/schema";
import type { Tx } from "./core";

export const sha256 = (s: string) => createHash("sha256").update(s).digest("hex");

export function canonical(v: unknown): string {
  if (v === null || typeof v !== "object") return JSON.stringify(v) ?? "null";
  if (Array.isArray(v)) return `[${v.map(canonical).join(",")}]`;
  const o = v as Record<string, unknown>;
  return `{${Object.keys(o)
    .filter((k) => o[k] !== undefined)
    .sort()
    .map((k) => `${JSON.stringify(k)}:${canonical(o[k])}`)
    .join(",")}}`;
}

type AuditInput = {
  actorId?: string | null;
  actorType?: "user" | "agent" | "system";
  action: string;
  entityType: string;
  entityId: string;
  payload?: Record<string, unknown>;
};

function computeHash(p: {
  prevHash: string; seq: number; tenantId: string; actorId: string; actorType: string;
  action: string; entityType: string; entityId: string; payload: unknown; createdAt: string;
}) {
  return sha256(
    [p.prevHash, p.seq, p.tenantId, p.actorId, p.actorType, p.action, p.entityType, p.entityId, canonical(p.payload), p.createdAt].join("|"),
  );
}

/** Append-only audit with a per-tenant sequence and hash chain (REQ-PLT-031). Must run inside the business transaction. */
export async function audit(tx: Tx, ctx: { tenantId: string; traceId?: string }, e: AuditInput) {
  await tx.execute(sql`select pg_advisory_xact_lock(hashtext(${ctx.tenantId}))`);
  const [last] = await tx
    .select({ seq: auditEvents.seq, hash: auditEvents.hash })
    .from(auditEvents)
    .where(eq(auditEvents.tenantId, ctx.tenantId))
    .orderBy(sql`${auditEvents.seq} desc`)
    .limit(1);
  const seq = (last?.seq ?? 0) + 1;
  const prevHash = last?.hash ?? "GENESIS";
  const createdAt = new Date();
  const payload = JSON.parse(JSON.stringify(e.payload ?? {})) as Record<string, unknown>;
  const actorId = e.actorId ?? "system";
  const actorType = e.actorType ?? "user";
  const hash = computeHash({
    prevHash, seq, tenantId: ctx.tenantId, actorId, actorType, action: e.action,
    entityType: e.entityType, entityId: e.entityId, payload, createdAt: createdAt.toISOString(),
  });
  await tx.insert(auditEvents).values({
    tenantId: ctx.tenantId, seq, actorId, actorType, action: e.action, entityType: e.entityType,
    entityId: e.entityId, payload, traceId: ctx.traceId ?? null, prevHash, hash, createdAt,
  });
}

export async function verifyChain(tenantId: string) {
  const rows = await db.select().from(auditEvents).where(eq(auditEvents.tenantId, tenantId)).orderBy(asc(auditEvents.seq));
  let prev = "GENESIS";
  let expectedSeq = 1;
  for (const r of rows) {
    const h = computeHash({
      prevHash: prev, seq: r.seq, tenantId, actorId: r.actorId ?? "system", actorType: r.actorType,
      action: r.action, entityType: r.entityType, entityId: r.entityId, payload: r.payload,
      createdAt: r.createdAt.toISOString(),
    });
    if (r.seq !== expectedSeq || r.prevHash !== prev || r.hash !== h) {
      return { ok: false as const, count: rows.length, brokenAt: r.seq };
    }
    prev = r.hash;
    expectedSeq++;
  }
  return { ok: true as const, count: rows.length, head: prev };
}

/** Transactional outbox: written in the same transaction as the state change (ADR-0009). */
export async function emit(tx: Tx, tenantId: string, type: string, payload: Record<string, unknown>) {
  await tx.insert(outboxEvents).values({ tenantId, type, payload });
}

export async function nextNumber(tx: Tx, tenantId: string, key: string, prefix: string) {
  const [row] = await tx
    .insert(sequences)
    .values({ tenantId, key, value: 1 })
    .onConflictDoUpdate({ target: [sequences.tenantId, sequences.key], set: { value: sql`${sequences.value} + 1` } })
    .returning({ value: sequences.value });
  return `${prefix}-${String(row.value).padStart(5, "0")}`;
}

export { and };
