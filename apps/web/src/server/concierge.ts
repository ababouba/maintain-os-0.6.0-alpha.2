import type { Locale } from "@/i18n";
import { callTool } from "./agents";
import type { Ctx } from "./core";
import { computeKpis } from "./kpi";

// Typed component registry (ADR-0013): agent output is only ever rendered through these card types.
export type Card =
  | { type: "navigate"; href: string; label: string }
  | { type: "work_order_list"; items: { id: string; number: string; title: string; status: string; priority: number; assetCode: string }[] }
  | { type: "asset_summary"; id: string; code: string; name: string; status: string; criticality: string; signals: { name: string; value: number | null; unit: string }[] }
  | { type: "kpi_tile"; label: string; value: string; definition: string }
  | { type: "proposal_confirm"; proposalId: string; title: string; href: string }
  | { type: "notice"; tone: "info" | "warn"; text: string };

const REQUIRED: Record<Card["type"], string[]> = {
  navigate: ["href", "label"],
  work_order_list: ["items"],
  asset_summary: ["id", "code", "name"],
  kpi_tile: ["label", "value"],
  proposal_confirm: ["proposalId", "title", "href"],
  notice: ["text"],
};
export function validateCard(c: unknown): c is Card {
  if (!c || typeof c !== "object") return false;
  const t = (c as { type?: string }).type as Card["type"] | undefined;
  if (!t || !(t in REQUIRED)) return false;
  return REQUIRED[t].every((k) => (c as Record<string, unknown>)[k] !== undefined);
}

const M: Record<string, Record<Locale, string>> = {
  help: {
    en: "I can list work orders, show an asset (e.g. P-101), show KPIs, open a page, or draft a work order: “create work order for P-101: noisy bearing”.",
    zh: "我可以列出工单、查看资产（如 P-101）、显示 KPI、打开页面，或起草工单：“为 P-101 创建工单：轴承异响”。",
    ar: "يمكنني عرض أوامر العمل أو أصل (مثل P-101) أو المؤشرات أو فتح صفحة أو صياغة أمر عمل: «أنشئ أمر عمل للأصل P-101: ضوضاء في المحمل».",
  },
  open: { en: "Open work orders:", zh: "未完成工单：", ar: "أوامر العمل المفتوحة:" },
  overdue: { en: "Overdue work orders:", zh: "逾期工单：", ar: "أوامر العمل المتأخرة:" },
  asset: { en: "Here is the asset:", zh: "资产信息：", ar: "هذا هو الأصل:" },
  noAsset: { en: "I could not find that asset code.", zh: "找不到该资产编码。", ar: "تعذر العثور على رمز الأصل." },
  needTitle: { en: "Please add a short title after a colon.", zh: "请在冒号后补充简短标题。", ar: "يرجى إضافة عنوان قصير بعد النقطتين." },
  proposed: { en: "I drafted a proposal. A supervisor must approve it in the Agent hub – nothing was created yet.", zh: "我已起草提案，需主管在智能体中心批准——目前尚未创建任何内容。", ar: "صغت مقترحًا. يجب أن يعتمده مشرف في مركز الوكلاء — لم يُنشأ شيء بعد." },
  denied: { en: "Not allowed:", zh: "不允许：", ar: "غير مسموح:" },
  kpis: { en: "Key indicators:", zh: "关键指标：", ar: "المؤشرات الرئيسية:" },
  nav: { en: "Opening", zh: "正在打开", ar: "فتح" },
};
const L = (k: string, l: Locale) => M[k][l];

const NAV: [RegExp, string, string][] = [
  [/inventory|stock|مخزون|库存/i, "/inventory", "Inventory"],
  [/signal|event|إشار|حدث|信号|事件/i, "/signals", "Signals"],
  [/preventive|\bpm\b|وقائي|预防/i, "/preventive", "Preventive"],
  [/agent|وكيل|智能体/i, "/agents", "Agent hub"],
  [/audit|تدقيق|审计/i, "/audit", "Audit"],
  [/asset|الأصول|资产/i, "/assets", "Assets"],
];

export async function concierge(ctx: Ctx, message: string): Promise<{ text: string; cards: Card[] }> {
  const msg = message.trim().slice(0, 500);
  const l = ctx.locale;
  const code = msg.match(/\b[A-Za-z]{1,3}-\d{2,4}\b/)?.[0];
  const cards: Card[] = [];
  const out = (text: string) => ({ text, cards: cards.filter(validateCard) });

  const wantsCreate = /(create|new|raise|draft|أنشئ|انشئ|أنشيء|创建|新建|起草)/i.test(msg) && /(work ?order|أمر عمل|أوامر عمل|工单)/i.test(msg);
  if (wantsCreate) {
    if (!code) return out(L("noAsset", l));
    const asset = (await callTool(ctx, "AGT-13", "assets.get", { code })).data as { id: string; code: string } | null | undefined;
    if (!asset) return out(L("noAsset", l));
    const title = msg.split(/[:：]/).slice(1).join(":").trim();
    if (title.length < 3) return out(L("needTitle", l));
    const r = await callTool(ctx, "AGT-13", "workorder.create_draft", { assetId: asset.id, title, description: `Requested via chat: ${msg}`, priority: 3, type: "corrective" }, {
      meta: { title: `Draft WO for ${asset.code}: ${title}`, summary: `Requested by ${ctx.user.name} in chat.`, rationale: ["Explicit user request via the concierge.", "Created as a DRAFT only; approval chain still applies."], evidence: [{ type: "chat", message: msg }], confidence: 0.9 },
    });
    if (r.outcome === "proposed" && r.proposalId) {
      cards.push({ type: "proposal_confirm", proposalId: r.proposalId, title, href: "/agents" });
      return out(L("proposed", l));
    }
    return out(`${L("denied", l)} ${r.reason ?? r.outcome}`);
  }

  if (code) {
    const asset = (await callTool(ctx, "AGT-13", "assets.get", { code })).data as { id: string; code: string; name: string; status: string; criticality: string } | null | undefined;
    if (!asset) return out(L("noAsset", l));
    const sig = ((await callTool(ctx, "AGT-13", "signals.latest", { assetId: asset.id })).data ?? []) as { name: string; value: number | null; unit: string }[];
    cards.push({ type: "asset_summary", ...asset, signals: sig.map((s) => ({ name: s.name, value: s.value, unit: s.unit })) });
    cards.push({ type: "navigate", href: `/assets/${asset.id}`, label: asset.code });
    return out(L("asset", l));
  }

  if (/overdue|late|متأخر|逾期/i.test(msg) || /(work ?order|backlog|open|أوامر|أمر عمل|工单|待办)/i.test(msg)) {
    const overdue = /overdue|late|متأخر|逾期/i.test(msg);
    const r = await callTool(ctx, "AGT-13", "workorders.search", { status: overdue ? "overdue" : "open" });
    const items = ((r.data ?? []) as { id: string; number: string; title: string; status: string; priority: number; assetCode: string }[]);
    cards.push({ type: "work_order_list", items });
    cards.push({ type: "navigate", href: "/work-orders", label: "Work orders" });
    return out(L(overdue ? "overdue" : "open", l));
  }

  if (/kpi|dashboard|indicator|لوحة|مؤشر|仪表盘|指标/i.test(msg)) {
    const k = await computeKpis(ctx.tenantId);
    for (const x of [k.backlog, k.overdue, k.pmCompliance]) cards.push({ type: "kpi_tile", label: x.label, value: x.display, definition: x.definition });
    return out(L("kpis", l));
  }

  for (const [re, href, label] of NAV) {
    if (re.test(msg)) {
      cards.push({ type: "navigate", href, label });
      return out(`${L("nav", l)} ${label}`);
    }
  }
  return out(L("help", l));
}
