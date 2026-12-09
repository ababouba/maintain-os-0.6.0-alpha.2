import { desc, eq } from "drizzle-orm";
import { db } from "@/db";
import { inventoryItems, stock, stockMovements } from "@/db/schema";
import { receiveAction } from "@/app/actions";
import { Badge, btn, Card, Empty, Flash, Hidden, inputCls, PageHeader, td as tdCls, th } from "@/components/ui";
import { pageCtx } from "@/server/page";

export default async function InventoryPage({ searchParams }: { searchParams: Promise<{ error?: string }> }) {
  const { error } = await searchParams;
  const p = await pageCtx();
  const { ctx, t, date, num } = p;
  const rows = await db.select({ i: inventoryItems, onHand: stock.onHand, reserved: stock.reserved }).from(inventoryItems).leftJoin(stock, eq(stock.itemId, inventoryItems.id)).where(eq(inventoryItems.tenantId, ctx.tenantId)).orderBy(inventoryItems.sku);
  const moves = await db.select({ m: stockMovements, sku: inventoryItems.sku }).from(stockMovements).innerJoin(inventoryItems, eq(inventoryItems.id, stockMovements.itemId)).where(eq(stockMovements.tenantId, ctx.tenantId)).orderBy(desc(stockMovements.createdAt)).limit(10);
  return (
    <>
      <PageHeader title={t("inv.title")} />
      <Flash error={error} />
      <Card>
        <div className="overflow-x-auto">
          <table className="w-full">
            <thead><tr><th className={th}>{t("inv.sku")}</th><th className={th}>{t("common.name")}</th><th className={th}>{t("inv.onHand")}</th><th className={th}>{t("inv.reserved")}</th><th className={th}>{t("inv.available")}</th><th className={th}>{t("inv.min")}</th><th className={th}>{t("inv.cost")}</th>{p.can("inventory.manage") && <th className={th}>{t("inv.receive")}</th>}</tr></thead>
            <tbody className="divide-y divide-line">
              {rows.map(({ i, onHand, reserved }) => {
                const avail = (onHand ?? 0) - (reserved ?? 0);
                return (
                  <tr key={i.id}>
                    <td className={`${tdCls} bidi-iso font-semibold`}>{i.sku}</td>
                    <td className={tdCls}>{i.name}{i.substituteOf && <div className="text-xs text-muted">{t("inv.substitute")}</div>}</td>
                    <td className={`${tdCls} tabular-nums`}>{num(onHand ?? 0, 2)}</td>
                    <td className={`${tdCls} tabular-nums`}>{num(reserved ?? 0, 2)}</td>
                    <td className={`${tdCls} tabular-nums`}>{num(avail, 2)} {avail < i.minQty && <Badge tone="red">{t("inv.lowStock")}</Badge>}</td>
                    <td className={`${tdCls} tabular-nums`}>{num(i.minQty, 0)}</td>
                    <td className={`${tdCls} tabular-nums`}>{num(i.unitCost, 2)}</td>
                    {p.can("inventory.manage") && (
                      <td className={tdCls}>
                        {onHand !== null && (
                          <form action={receiveAction} className="flex gap-1.5">
                            <Hidden name="path" value="/inventory" /><Hidden name="itemId" value={i.id} />
                            <input name="qty" type="number" min="1" step="any" defaultValue={1} aria-label={t("common.qty")} className={`${inputCls} w-20`} />
                            <button className={btn}>+</button>
                          </form>
                        )}
                      </td>
                    )}
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </Card>
      <Card title={t("inv.movements")} className="mt-4">
        {moves.length === 0 ? <Empty text={t("common.noData")} /> : (
          <ul className="divide-y divide-line text-sm">
            {moves.map(({ m, sku }) => <li key={m.id} className="flex justify-between py-1.5"><span><span className="bidi-iso font-medium">{sku}</span> · {m.type}</span><span>{m.type === "issue" ? "−" : "+"}{num(m.qty, 2)} · <span className="text-xs text-muted">{date(m.createdAt)}</span></span></li>)}
          </ul>
        )}
      </Card>
    </>
  );
}
