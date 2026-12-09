"use server";

import { randomUUID } from "node:crypto";
import { and, eq, isNull } from "drizzle-orm";
import { revalidatePath } from "next/cache";
import { cookies } from "next/headers";
import { redirect } from "next/navigation";
import { db } from "@/db";
import { notifications } from "@/db/schema";
import { isLocale } from "@/i18n";
import { decideProposal, runTriage, setKillSwitch } from "@/server/agents";
import { addMeterReading, createAsset } from "@/server/assets";
import { ApiError, type Ctx } from "@/server/core";
import { getCtx } from "@/server/ctx";
import { createRequest, screenRequest } from "@/server/demand";
import { issueStock, receiveStock } from "@/server/inventory";
import { runJob } from "@/server/jobs";
import { audit } from "@/server/kernel";
import { createPlan } from "@/server/pm";
import { assessEvent, setScenario, tickSimulator } from "@/server/signals";
import { addComment, addLabor, assignWo, createWorkOrder, setPermit, transitionWo } from "@/server/workorders";

const s = (fd: FormData, k: string) => String(fd.get(k) ?? "").trim();
const n = (fd: FormData, k: string) => Number(fd.get(k) ?? 0);

function back(fd: FormData) {
  const p = s(fd, "path");
  return p.startsWith("/") && !p.startsWith("//") ? p : "/";
}

/** Runs a mutation; ApiErrors become a flash message instead of a crash. Optional return value = redirect target. */
async function act(fd: FormData, fn: (ctx: Ctx) => Promise<string | void>) {
  const path = back(fd);
  let target: string | undefined;
  let error: string | undefined;
  try {
    target = (await fn(await getCtx())) || undefined;
  } catch (e) {
    if (e instanceof ApiError) error = e.message;
    else throw e;
  }
  revalidatePath("/", "layout");
  if (error) redirect(`${path}${path.includes("?") ? "&" : "?"}error=${encodeURIComponent(error)}`);
  redirect(target ?? path);
}

export async function setLocale(fd: FormData) {
  const l = s(fd, "locale");
  if (isLocale(l)) (await cookies()).set("locale", l, { path: "/", maxAge: 31_536_000 });
  redirect(back(fd));
}

export async function setUser(fd: FormData) {
  (await cookies()).set("uid", s(fd, "uid"), { path: "/", maxAge: 31_536_000 });
  redirect(back(fd));
}

export const createRequestAction = async (fd: FormData) =>
  act(fd, (ctx) => createRequest(ctx, { assetId: s(fd, "assetId") || null, title: s(fd, "title"), description: s(fd, "description"), priority: n(fd, "priority") || 3 }));

export const screenRequestAction = async (fd: FormData) =>
  act(fd, async (ctx) => {
    const a = s(fd, "action") as "convert" | "reject" | "duplicate";
    await screenRequest(ctx, s(fd, "id"), a, { feedback: s(fd, "feedback"), duplicateNumber: s(fd, "duplicateNumber") });
  });

export const createWorkOrderAction = async (fd: FormData) =>
  act(fd, async (ctx) => {
    const wo = await createWorkOrder(ctx, {
      assetId: s(fd, "assetId"), title: s(fd, "title"), description: s(fd, "description"), type: s(fd, "type") || "corrective",
      priority: n(fd, "priority") || 3, permitRequired: fd.get("permitRequired") === "on", assignedTo: s(fd, "assignedTo") || null,
    });
    return `/work-orders/${wo.id}`;
  });

export const transitionAction = async (fd: FormData) =>
  act(fd, async (ctx) => {
    await transitionWo(ctx, s(fd, "id"), s(fd, "action"), {
      expectedVersion: fd.get("version") ? n(fd, "version") : undefined,
      scheduledStart: s(fd, "scheduledStart") ? `${s(fd, "scheduledStart")}:00Z` : undefined,
      failureMode: s(fd, "failureMode"), failureCause: s(fd, "failureCause"), remedy: s(fd, "remedy"),
      notes: s(fd, "notes"), emergencyReason: s(fd, "emergencyReason"),
    });
  });

export const permitAction = async (fd: FormData) => act(fd, (ctx) => setPermit(ctx, s(fd, "id"), s(fd, "step") as "request" | "issue" | "close"));
export const laborAction = async (fd: FormData) => act(fd, (ctx) => addLabor(ctx, s(fd, "id"), n(fd, "hours"), s(fd, "note")));
export const commentAction = async (fd: FormData) => act(fd, (ctx) => addComment(ctx, "work_order", s(fd, "id"), s(fd, "body")));
export const assignAction = async (fd: FormData) => act(fd, (ctx) => assignWo(ctx, s(fd, "id"), s(fd, "userId") || null));

export const issuePartAction = async (fd: FormData) =>
  act(fd, async (ctx) => {
    await issueStock(ctx, { itemId: s(fd, "itemId"), qty: n(fd, "qty"), workOrderId: s(fd, "workOrderId") || null, idempotencyKey: s(fd, "idem") || randomUUID() });
  });

export const receiveAction = async (fd: FormData) => act(fd, (ctx) => receiveStock(ctx, { itemId: s(fd, "itemId"), qty: n(fd, "qty") }));

export const createAssetAction = async (fd: FormData) =>
  act(fd, async (ctx) => {
    const a = await createAsset(ctx, {
      code: s(fd, "code"), name: s(fd, "name"), classCode: s(fd, "classCode") || "GENERIC", criticality: s(fd, "criticality") || "C",
      parentId: s(fd, "parentId") || null, location: s(fd, "location"), manufacturer: s(fd, "manufacturer"), serial: s(fd, "serial"),
    });
    return `/assets/${a.id}`;
  });

export const meterReadingAction = async (fd: FormData) => act(fd, (ctx) => addMeterReading(ctx, s(fd, "meterId"), n(fd, "value")));

export const createPlanAction = async (fd: FormData) =>
  act(fd, (ctx) =>
    createPlan(ctx, {
      assetId: s(fd, "assetId"), name: s(fd, "name"), triggerType: s(fd, "triggerType"),
      intervalDays: n(fd, "intervalDays") || undefined, meterId: s(fd, "meterId") || undefined, meterInterval: n(fd, "meterInterval") || undefined,
      jobPlan: s(fd, "jobPlan"), permitRequired: fd.get("permitRequired") === "on",
    }),
  );

export const runJobAction = async (fd: FormData) => act(fd, async (ctx) => void (await runJob(ctx, s(fd, "job"))));

export const simulateAction = async (fd: FormData) =>
  act(fd, async (ctx) => {
    if (s(fd, "scenario")) await setScenario(ctx, s(fd, "scenario"));
    await tickSimulator(ctx, n(fd, "count") || 5);
  });

export const assessEventAction = async (fd: FormData) => act(fd, (ctx) => assessEvent(ctx, s(fd, "id"), s(fd, "action") as "acknowledge" | "dismiss"));
export const triageAction = async (fd: FormData) => act(fd, async (ctx) => void (await runTriage(ctx, s(fd, "id"))));
export const decideAction = async (fd: FormData) => act(fd, async (ctx) => void (await decideProposal(ctx, s(fd, "id"), s(fd, "decision") === "approve")));
export const killAction = async (fd: FormData) => act(fd, (ctx) => setKillSwitch(ctx, s(fd, "on") === "1"));

export const probeAction = async (fd: FormData) =>
  act(fd, async (ctx) => {
    await db.transaction((tx) =>
      audit(tx, ctx, { actorId: ctx.user.id, action: "ot.write_attempt.refused", entityType: "ot", entityId: s(fd, "tag") || "unknown", payload: { tag: s(fd, "tag"), value: s(fd, "value") } }),
    );
    throw new ApiError(403, "ot-read-only", "Write refused: the platform has no write path to plant control systems. The attempt was audited.");
  });

export async function ackAction(fd: FormData) {
  const ctx = await getCtx();
  const id = s(fd, "id");
  await db.update(notifications).set({ ackAt: new Date(), readAt: new Date() }).where(and(eq(notifications.id, id), eq(notifications.userId, ctx.user.id)));
  revalidatePath("/", "layout");
  redirect(back(fd));
}

export async function markAllReadAction(fd: FormData) {
  const ctx = await getCtx();
  await db.update(notifications).set({ readAt: new Date() }).where(and(eq(notifications.userId, ctx.user.id), isNull(notifications.readAt), eq(notifications.ackRequired, false)));
  revalidatePath("/", "layout");
  redirect(back(fd));
}
