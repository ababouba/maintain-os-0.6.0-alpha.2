import { desc, eq } from "drizzle-orm";
import { db } from "@/db";
import { agentProposals, agentToolCalls } from "@/db/schema";
import { decideAction, killAction } from "@/app/actions";
import { Badge, btn, btnDanger, btnPrimary, Card, Empty, Flash, Hidden, PageHeader, td as tdCls, th, type Tone } from "@/components/ui";
import { getMatrix, isKilled } from "@/server/agents";
import { pageCtx } from "@/server/page";
import { AGENTS, RISKS, TOOL_META, type Level } from "@/server/policy";

const lvlTone: Record<Level, Tone> = { act: "green", propose: "blue", inform: "slate", deny: "red" };
const pTone: Record<string, Tone> = { pending: "amber", approved: "blue", rejected: "slate", executed: "green", denied: "red" };

export default async function AgentsPage({ searchParams }: { searchParams: Promise<{ error?: string }> }) {
  const { error } = await searchParams;
  const p = await pageCtx();
  const { ctx, t, td, date } = p;
  const [proposals, calls, matrix, killed] = await Promise.all([
    db.select().from(agentProposals).where(eq(agentProposals.tenantId, ctx.tenantId)).orderBy(desc(agentProposals.createdAt)).limit(30),
    db.select().from(agentToolCalls).where(eq(agentToolCalls.tenantId, ctx.tenantId)).orderBy(desc(agentToolCalls.createdAt)).limit(15),
    getMatrix(ctx.tenantId),
    isKilled(ctx.tenantId),
  ]);
  const sorted = [...proposals].sort((a, b) => Number(b.status === "pending") - Number(a.status === "pending"));

  return (
    <>
      <PageHeader title={t("agt.title")} subtitle={t("agt.disclaimer")} />
      <Flash error={error} />
      <div className="grid gap-4 xl:grid-cols-[1fr_380px]">
        <div className="space-y-4">
          <Card title={t("agt.proposals")}>
            {sorted.length === 0 ? <Empty text={t("agt.noProposals")} /> : (
              <ul className="space-y-4">
                {sorted.map((pr) => (
                  <li key={pr.id} className="rounded-md border border-line p-3">
                    <div className="flex flex-wrap items-start justify-between gap-2">
                      <div>
                        <div className="font-medium">{pr.title}</div>
                        <div className="mt-1 flex flex-wrap items-center gap-2 text-xs text-muted">
                          <Badge>{pr.agentId} · {AGENTS[pr.agentId as keyof typeof AGENTS]?.name}</Badge>
                          <Badge tone="purple">{t("agt.risk")} {pr.riskClass}</Badge>
                          <Badge tone={pTone[pr.status]}>{td("pstat", pr.status)}</Badge>
                          <span>{t("agt.confidence")}: {Math.round(pr.confidence * 100)}%</span>
                          <span>{date(pr.createdAt)}</span>
                          {pr.resultRef && <span className="bidi-iso">→ {pr.resultRef}</span>}
                        </div>
                      </div>
                      {pr.status === "pending" && p.can("agent.decide") && (
                        <div className="flex gap-2">
                          <form action={decideAction}><Hidden name="path" value="/agents" /><Hidden name="id" value={pr.id} /><button name="decision" value="approve" className={btnPrimary}>{t("agt.approve")}</button></form>
                          <form action={decideAction}><Hidden name="path" value="/agents" /><Hidden name="id" value={pr.id} /><button name="decision" value="reject" className={btn}>{t("agt.reject")}</button></form>
                        </div>
                      )}
                    </div>
                    <details className="mt-2 text-sm" open={pr.status === "pending"}>
                      <summary className="cursor-pointer text-xs font-semibold text-muted">{t("agt.rationale")} / {t("agt.evidence")}</summary>
                      <ul className="mt-2 list-disc space-y-1 ps-5">{pr.rationale.map((r, i) => <li key={i}>{r}</li>)}</ul>
                      <ul className="mt-2 space-y-1 text-xs text-muted">
                        {pr.evidence.map((e, i) => <li key={i} className="bidi-iso">{JSON.stringify(e)}</li>)}
                      </ul>
                    </details>
                  </li>
                ))}
              </ul>
            )}
          </Card>
          <Card title={t("agt.calls")}>
            <div className="overflow-x-auto">
              <table className="w-full">
                <thead><tr><th className={th}>{t("common.date")}</th><th className={th}>Agent</th><th className={th}>Tool</th><th className={th}>{t("agt.risk")}</th><th className={th}>{t("common.status")}</th></tr></thead>
                <tbody className="divide-y divide-line">
                  {calls.map((c) => (
                    <tr key={c.id}>
                      <td className={`${tdCls} text-xs`}>{date(c.createdAt)}</td>
                      <td className={`${tdCls} bidi-iso`}>{c.agentId}</td>
                      <td className={`${tdCls} bidi-iso text-xs`}>{c.tool}</td>
                      <td className={tdCls}>{c.riskClass}</td>
                      <td className={tdCls}><Badge tone={c.outcome === "denied" ? "red" : c.outcome === "error" ? "amber" : "green"}>{c.outcome}</Badge>{c.reason && <span className="ms-1 text-xs text-muted">{c.reason}</span>}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </Card>
        </div>
        <div className="space-y-4">
          <Card title={t("agt.killSwitch")}>
            <p className={`mb-3 text-sm font-medium ${killed ? "text-red-700" : "text-emerald-700"}`}>{killed ? t("agt.killOn") : t("agt.killOff")}</p>
            {p.can("agent.kill") && (
              <form action={killAction}>
                <Hidden name="path" value="/agents" /><Hidden name="on" value={killed ? "0" : "1"} />
                <button className={killed ? btn : btnDanger}>{killed ? t("agt.release") : t("agt.engage")}</button>
              </form>
            )}
          </Card>
          <Card title={t("agt.policy")}>
            <table className="w-full text-sm">
              <thead><tr><th className={th}>Agent</th>{RISKS.map((r) => <th key={r} className={th}>{r}</th>)}</tr></thead>
              <tbody className="divide-y divide-line">
                {Object.entries(matrix).map(([agent, row]) => (
                  <tr key={agent}>
                    <td className={`${tdCls} bidi-iso font-medium`}>{agent}</td>
                    {RISKS.map((r) => <td key={r} className={tdCls}><Badge tone={lvlTone[row[r] ?? "deny"]}>{td("lvl", row[r] ?? "deny")}</Badge></td>)}
                  </tr>
                ))}
              </tbody>
            </table>
          </Card>
          <Card title={t("agt.tools")}>
            <ul className="divide-y divide-line text-sm">
              {Object.entries(TOOL_META).map(([name, m]) => (
                <li key={name} className="py-2"><span className="bidi-iso font-medium">{name}</span> <Badge tone={m.risk === "R4" ? "red" : m.risk === "R0" ? "green" : "amber"}>{m.risk}</Badge><div className="text-xs text-muted">{m.description}</div></li>
              ))}
            </ul>
          </Card>
        </div>
      </div>
    </>
  );
}
