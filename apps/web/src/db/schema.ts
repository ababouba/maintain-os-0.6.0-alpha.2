import { sql } from "drizzle-orm";
import {
  bigserial,
  boolean,
  doublePrecision,
  index,
  integer,
  jsonb,
  pgTable,
  text,
  timestamp,
  uniqueIndex,
  uuid,
} from "drizzle-orm/pg-core";
import { uuidv7 } from "@/lib/uuid7";

const id = () => uuid("id").primaryKey().$defaultFn(uuidv7);
const tenantId = () => uuid("tenant_id").notNull();
const ts = (name: string) => timestamp(name, { withTimezone: true, mode: "date" });
const createdAt = () => ts("created_at").notNull().defaultNow();

// ---------- Tenancy ----------
export const tenants = pgTable("tenants", {
  id: id(),
  name: text("name").notNull(),
  slug: text("slug").notNull().unique(),
  createdAt: createdAt(),
});

export const sites = pgTable("sites", {
  id: id(),
  tenantId: tenantId().references(() => tenants.id),
  code: text("code").notNull(),
  name: text("name").notNull(),
  createdAt: createdAt(),
});

export const users = pgTable("users", {
  id: id(),
  tenantId: tenantId().references(() => tenants.id),
  name: text("name").notNull(),
  email: text("email").notNull(),
  role: text("role").notNull(), // admin | planner | supervisor | technician | requester
  locale: text("locale").notNull().default("en"),
  createdAt: createdAt(),
});

export const sequences = pgTable(
  "sequences",
  {
    tenantId: tenantId(),
    key: text("key").notNull(),
    value: integer("value").notNull().default(0),
  },
  (t) => [uniqueIndex("sequences_uq").on(t.tenantId, t.key)],
);

// ---------- Assets ----------
export const assets = pgTable(
  "assets",
  {
    id: id(),
    tenantId: tenantId().references(() => tenants.id),
    siteId: uuid("site_id").references(() => sites.id),
    parentId: uuid("parent_id"),
    code: text("code").notNull(),
    name: text("name").notNull(),
    classCode: text("class_code").notNull().default("GENERIC"),
    criticality: text("criticality").notNull().default("C"), // A | B | C
    status: text("status").notNull().default("operating"), // operating | down | standby
    location: text("location"),
    manufacturer: text("manufacturer"),
    serial: text("serial"),
    createdAt: createdAt(),
    updatedAt: ts("updated_at").notNull().defaultNow(),
  },
  (t) => [uniqueIndex("assets_code_uq").on(t.tenantId, t.code), index("assets_parent_idx").on(t.parentId)],
);

export const meters = pgTable("meters", {
  id: id(),
  tenantId: tenantId().references(() => tenants.id),
  assetId: uuid("asset_id").notNull().references(() => assets.id),
  name: text("name").notNull(),
  unit: text("unit").notNull(),
  cumulative: doublePrecision("cumulative").notNull().default(0),
  lastRaw: doublePrecision("last_raw"),
  rolloverAt: doublePrecision("rollover_at"),
  lastReadAt: ts("last_read_at"),
});

export const meterReadings = pgTable(
  "meter_readings",
  {
    id: id(),
    tenantId: tenantId(),
    meterId: uuid("meter_id").notNull().references(() => meters.id),
    raw: doublePrecision("raw").notNull(),
    cumulative: doublePrecision("cumulative").notNull(),
    rollover: boolean("rollover").notNull().default(false),
    readAt: ts("read_at").notNull().defaultNow(),
  },
  (t) => [index("meter_readings_idx").on(t.meterId, t.readAt)],
);

// ---------- Failure taxonomy ----------
export const failureCodes = pgTable(
  "failure_codes",
  {
    id: id(),
    tenantId: tenantId(),
    kind: text("kind").notNull(), // mode | cause | remedy
    code: text("code").notNull(),
    name: text("name").notNull(),
    classCode: text("class_code"), // null = valid for all classes
    version: integer("version").notNull().default(1),
  },
  (t) => [uniqueIndex("failure_codes_uq").on(t.tenantId, t.kind, t.code)],
);

// ---------- Demand ----------
export const workRequests = pgTable("work_requests", {
  id: id(),
  tenantId: tenantId().references(() => tenants.id),
  number: text("number").notNull(),
  assetId: uuid("asset_id").references(() => assets.id),
  title: text("title").notNull(),
  description: text("description"),
  priority: integer("priority").notNull().default(3),
  status: text("status").notNull().default("new"), // new | converted | rejected | duplicate
  source: text("source").notNull().default("portal"),
  requesterId: uuid("requester_id").references(() => users.id),
  duplicateOfId: uuid("duplicate_of_id"),
  workOrderId: uuid("work_order_id"),
  slaDueAt: ts("sla_due_at"),
  feedback: text("feedback"),
  createdAt: createdAt(),
});

// ---------- Work orders ----------
export const workOrders = pgTable(
  "work_orders",
  {
    id: id(),
    tenantId: tenantId().references(() => tenants.id),
    number: text("number").notNull(),
    assetId: uuid("asset_id").notNull().references(() => assets.id),
    title: text("title").notNull(),
    description: text("description"),
    type: text("type").notNull().default("corrective"),
    priority: integer("priority").notNull().default(3), // 1 urgent .. 4 low
    status: text("status").notNull().default("draft"),
    assignedTo: uuid("assigned_to").references(() => users.id),
    requestId: uuid("request_id"),
    pmPlanId: uuid("pm_plan_id"),
    sourceEventId: uuid("source_event_id"),
    permitRequired: boolean("permit_required").notNull().default(false),
    permitStatus: text("permit_status").notNull().default("none"), // none | requested | issued | closed
    scheduledStart: ts("scheduled_start"),
    dueAt: ts("due_at"),
    startedAt: ts("started_at"),
    completedAt: ts("completed_at"),
    closedAt: ts("closed_at"),
    failureMode: text("failure_mode"),
    failureCause: text("failure_cause"),
    remedy: text("remedy"),
    completionNotes: text("completion_notes"),
    emergencyReason: text("emergency_reason"),
    createdBy: uuid("created_by").references(() => users.id),
    completedBy: uuid("completed_by"),
    version: integer("version").notNull().default(1),
    createdAt: createdAt(),
    updatedAt: ts("updated_at").notNull().defaultNow(),
  },
  (t) => [
    uniqueIndex("wo_number_uq").on(t.tenantId, t.number),
    index("wo_status_idx").on(t.tenantId, t.status),
    index("wo_asset_idx").on(t.assetId),
    // duplicate prevention: one open PM work order per plan
    uniqueIndex("wo_open_pm_uq")
      .on(t.tenantId, t.pmPlanId)
      .where(sql`pm_plan_id is not null and status not in ('completed','closed','cancelled')`),
  ],
);

export const woLabor = pgTable("wo_labor", {
  id: id(),
  tenantId: tenantId(),
  workOrderId: uuid("work_order_id").notNull().references(() => workOrders.id),
  userId: uuid("user_id").references(() => users.id),
  hours: doublePrecision("hours").notNull(),
  note: text("note"),
  createdAt: createdAt(),
});

export const comments = pgTable(
  "comments",
  {
    id: id(),
    tenantId: tenantId(),
    entityType: text("entity_type").notNull(),
    entityId: uuid("entity_id").notNull(),
    authorId: uuid("author_id"),
    authorType: text("author_type").notNull().default("user"),
    body: text("body").notNull(),
    createdAt: createdAt(),
  },
  (t) => [index("comments_entity_idx").on(t.entityType, t.entityId)],
);

// ---------- Inventory ----------
export const storerooms = pgTable("storerooms", {
  id: id(),
  tenantId: tenantId().references(() => tenants.id),
  name: text("name").notNull(),
});

export const inventoryItems = pgTable(
  "inventory_items",
  {
    id: id(),
    tenantId: tenantId().references(() => tenants.id),
    sku: text("sku").notNull(),
    name: text("name").notNull(),
    uom: text("uom").notNull().default("ea"),
    minQty: doublePrecision("min_qty").notNull().default(0),
    unitCost: doublePrecision("unit_cost").notNull().default(0),
    substituteOf: uuid("substitute_of"), // approved equivalence
  },
  (t) => [uniqueIndex("inventory_sku_uq").on(t.tenantId, t.sku)],
);

export const stock = pgTable(
  "stock",
  {
    id: id(),
    tenantId: tenantId(),
    storeroomId: uuid("storeroom_id").notNull().references(() => storerooms.id),
    itemId: uuid("item_id").notNull().references(() => inventoryItems.id),
    onHand: doublePrecision("on_hand").notNull().default(0),
    reserved: doublePrecision("reserved").notNull().default(0),
  },
  (t) => [uniqueIndex("stock_uq").on(t.storeroomId, t.itemId)],
);

export const stockMovements = pgTable(
  "stock_movements",
  {
    id: id(),
    tenantId: tenantId(),
    itemId: uuid("item_id").notNull().references(() => inventoryItems.id),
    storeroomId: uuid("storeroom_id").notNull().references(() => storerooms.id),
    type: text("type").notNull(), // receipt | issue | return | adjust
    qty: doublePrecision("qty").notNull(),
    workOrderId: uuid("work_order_id"),
    idempotencyKey: text("idempotency_key"),
    actorId: uuid("actor_id"),
    createdAt: createdAt(),
  },
  (t) => [
    uniqueIndex("movement_idem_uq").on(t.tenantId, t.idempotencyKey).where(sql`idempotency_key is not null`),
  ],
);

// ---------- Preventive ----------
export const pmPlans = pgTable("pm_plans", {
  id: id(),
  tenantId: tenantId().references(() => tenants.id),
  assetId: uuid("asset_id").notNull().references(() => assets.id),
  name: text("name").notNull(),
  triggerType: text("trigger_type").notNull().default("time"), // time | meter | combined
  intervalDays: integer("interval_days"),
  meterId: uuid("meter_id"),
  meterInterval: doublePrecision("meter_interval"),
  lastDoneAt: ts("last_done_at"),
  lastMeterValue: doublePrecision("last_meter_value").notNull().default(0),
  toleranceDays: integer("tolerance_days").notNull().default(3),
  callHorizonDays: integer("call_horizon_days").notNull().default(7),
  priority: integer("priority").notNull().default(3),
  jobPlan: text("job_plan"),
  permitRequired: boolean("permit_required").notNull().default(false),
  active: boolean("active").notNull().default(true),
  version: integer("version").notNull().default(1),
  createdAt: createdAt(),
});

// ---------- OT signals (read-only) ----------
export const signals = pgTable(
  "signals",
  {
    id: id(),
    tenantId: tenantId().references(() => tenants.id),
    assetId: uuid("asset_id").notNull().references(() => assets.id),
    tag: text("tag").notNull(), // UNS-style topic path
    name: text("name").notNull(),
    unit: text("unit").notNull(),
    source: text("source").notNull().default("simulator"),
    baseline: doublePrecision("baseline").notNull().default(0),
    noise: doublePrecision("noise").notNull().default(0.1),
    warnHigh: doublePrecision("warn_high"),
    alarmHigh: doublePrecision("alarm_high"),
    persistence: integer("persistence").notNull().default(3),
    lastValue: doublePrecision("last_value"),
    lastAt: ts("last_at"),
    lastQuality: text("last_quality"),
  },
  (t) => [uniqueIndex("signals_tag_uq").on(t.tenantId, t.tag)],
);

export const signalSamples = pgTable(
  "signal_samples",
  {
    id: bigserial("id", { mode: "number" }).primaryKey(),
    tenantId: tenantId(),
    signalId: uuid("signal_id").notNull().references(() => signals.id),
    ts: ts("ts").notNull(),
    value: doublePrecision("value").notNull(),
    quality: text("quality").notNull().default("good"), // good | uncertain | bad
  },
  (t) => [uniqueIndex("signal_samples_uq").on(t.signalId, t.ts)],
);

export const conditionEvents = pgTable("condition_events", {
  id: id(),
  tenantId: tenantId().references(() => tenants.id),
  assetId: uuid("asset_id").notNull().references(() => assets.id),
  signalId: uuid("signal_id").references(() => signals.id),
  kind: text("kind").notNull().default("threshold"), // threshold | instrument
  severity: text("severity").notNull(), // warning | alarm
  status: text("status").notNull().default("new"), // new | acknowledged | assessed | dismissed | converted
  message: text("message").notNull(),
  value: doublePrecision("value"),
  threshold: doublePrecision("threshold"),
  workOrderId: uuid("work_order_id"),
  createdAt: createdAt(),
});

// ---------- Agents ----------
export const agentProposals = pgTable("agent_proposals", {
  id: id(),
  tenantId: tenantId().references(() => tenants.id),
  agentId: text("agent_id").notNull(),
  tool: text("tool").notNull(),
  title: text("title").notNull(),
  summary: text("summary").notNull(),
  rationale: jsonb("rationale").$type<string[]>().notNull().default([]),
  evidence: jsonb("evidence").$type<Record<string, unknown>[]>().notNull().default([]),
  payload: jsonb("payload").$type<Record<string, unknown>>().notNull().default({}),
  riskClass: text("risk_class").notNull(),
  confidence: doublePrecision("confidence").notNull().default(0.5),
  status: text("status").notNull().default("pending"), // pending | approved | rejected | executed | denied
  sourceType: text("source_type"),
  sourceId: uuid("source_id"),
  decidedBy: uuid("decided_by"),
  decidedAt: ts("decided_at"),
  resultRef: text("result_ref"),
  createdAt: createdAt(),
});

export const agentToolCalls = pgTable("agent_tool_calls", {
  id: id(),
  tenantId: tenantId(),
  agentId: text("agent_id").notNull(),
  tool: text("tool").notNull(),
  riskClass: text("risk_class"),
  level: text("level").notNull(), // inform | propose | act | deny
  dryRun: boolean("dry_run").notNull().default(false),
  outcome: text("outcome").notNull(), // executed | proposed | denied | dry_run | error
  reason: text("reason"),
  input: jsonb("input").$type<Record<string, unknown>>().notNull().default({}),
  traceId: text("trace_id"),
  createdAt: createdAt(),
});

export const settings = pgTable(
  "settings",
  {
    id: id(),
    tenantId: tenantId(),
    key: text("key").notNull(),
    value: jsonb("value").$type<unknown>().notNull(),
    version: integer("version").notNull().default(1),
    updatedBy: uuid("updated_by"),
    updatedAt: ts("updated_at").notNull().defaultNow(),
  },
  (t) => [uniqueIndex("settings_uq").on(t.tenantId, t.key)],
);

// ---------- Platform kernel ----------
export const auditEvents = pgTable(
  "audit_events",
  {
    id: id(),
    tenantId: tenantId(),
    seq: integer("seq").notNull(),
    actorId: text("actor_id"),
    actorType: text("actor_type").notNull().default("user"),
    action: text("action").notNull(),
    entityType: text("entity_type").notNull(),
    entityId: text("entity_id").notNull(),
    payload: jsonb("payload").$type<Record<string, unknown>>().notNull().default({}),
    traceId: text("trace_id"),
    prevHash: text("prev_hash").notNull(),
    hash: text("hash").notNull(),
    createdAt: ts("created_at").notNull(),
  },
  (t) => [uniqueIndex("audit_seq_uq").on(t.tenantId, t.seq)],
);

export const idempotencyKeys = pgTable(
  "idempotency_keys",
  {
    id: id(),
    tenantId: tenantId(),
    key: text("key").notNull(),
    requestHash: text("request_hash").notNull(),
    status: integer("status").notNull(),
    body: text("body").notNull(),
    createdAt: createdAt(),
  },
  (t) => [uniqueIndex("idem_uq").on(t.tenantId, t.key)],
);

export const outboxEvents = pgTable("outbox_events", {
  id: id(),
  tenantId: tenantId(),
  type: text("type").notNull(),
  payload: jsonb("payload").$type<Record<string, unknown>>().notNull().default({}),
  createdAt: createdAt(),
  publishedAt: ts("published_at"),
});

export const jobRuns = pgTable("job_runs", {
  id: id(),
  tenantId: tenantId(),
  name: text("name").notNull(),
  status: text("status").notNull().default("running"),
  result: jsonb("result").$type<Record<string, unknown>>(),
  startedAt: ts("started_at").notNull().defaultNow(),
  finishedAt: ts("finished_at"),
});

export const notifications = pgTable("notifications", {
  id: id(),
  tenantId: tenantId(),
  userId: uuid("user_id").notNull().references(() => users.id),
  title: text("title").notNull(),
  body: text("body"),
  href: text("href"),
  ackRequired: boolean("ack_required").notNull().default(false),
  ackAt: ts("ack_at"),
  escalateAt: ts("escalate_at"),
  escalated: boolean("escalated").notNull().default(false),
  readAt: ts("read_at"),
  createdAt: createdAt(),
});

export const safetyTemplates = pgTable(
  "safety_templates",
  {
    id: id(),
    tenantId: tenantId(),
    code: text("code").notNull(),
    locale: text("locale").notNull(),
    text: text("text").notNull(),
    hash: text("hash").notNull(), // sha256 of approved text
    approvedBy: text("approved_by").notNull(),
    approvedAt: ts("approved_at").notNull().defaultNow(),
  },
  (t) => [uniqueIndex("safety_tpl_uq").on(t.tenantId, t.code, t.locale)],
);
