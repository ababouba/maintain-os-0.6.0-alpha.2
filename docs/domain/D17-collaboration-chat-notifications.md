# D17 — Collaboration, Chat, Notifications (module `collab`)

**Purpose:** human-human and human-agent communication anchored to work and assets, with alert discipline.
**Source lineage:** reference §19 (collaboration and notifications), architecture 14 section 7 alarm discipline. [STD] ISA-18.2 / EEMUA 191 principles.

## Requirements
- **REQ-COL-001** [P1|S1|T] Entity-anchored threads (asset, work order, request, permit, event, proposal) with mentions, replies, attachments, voice notes, and translation display preferences.
- **REQ-COL-002** [P1|S3|T] Agent chat dock with persistent sessions, context chips (`@asset`, site, time window), slash commands (create, explain, compare, schedule, find, summarize, delegate), and message cards.
- **REQ-COL-003** [P0|S1|T] Notification engine: rules by event type, severity, role, asset criticality, site, time; recipients resolved from roles, crews, on-call, and watchers.
- **REQ-COL-004** [P1|S1|T] Channels: in-app inbox, push, email, SMS; optional connectors (WhatsApp, Telegram, WeCom, DingTalk, Feishu) subject to OQ-09; one-way HMI/Andon message publication for operator panels via approved non-OT-command channels.
- **REQ-COL-005** [P0|S1|T] Every notification has an expected response (acknowledge, approve, act, inform-only flagged) and a response deadline; no response expected means digest, not interrupt (CON-072).
- **REQ-COL-006** [P1|S1|T] Acknowledgment tracking, escalation chains with timers, and on-call rotations.
- **REQ-COL-007** [P1|S4|T] Quiet hours, do-not-disturb, preferences per user and channel, with critical overrides defined by policy.
- **REQ-COL-008** [P1|S1|T] Digests (shift, daily, weekly) generated deterministically with optional agent narrative (AGT-08, AGT-06).
- **REQ-COL-009** [P1|S4|T] Message templates per language with approval for safety-relevant templates (CON-030).
- **REQ-COL-010** [P0|S4|T] **Notification budgets and flood control:** average at most 1 notification per recipient per 10 minutes, hard cap 2 (configurable), flood grouping, duplicate suppression, and budget dashboards; critical safety-relevant messages bypass batching but not rationalization.
- **REQ-COL-011** [P1|S4|T] Delegation UI: grant, scope, time-box, and revoke agent delegations; show active delegations; one-click revoke.
- **REQ-COL-012** [P1|S1|T] Announcements and shift handover notes with read receipts.
- **REQ-COL-013** [P1|S1|T] All outbound messages are logged with template version, recipient, channel, locale, delivery status, and acknowledgments.
- **REQ-COL-014** [P2|S4|T] Message cards: typed, localized, actionable cards (approve, snooze, reassign) rendering identically across channels where supported.
- **REQ-COL-015** [P2|S4|T] Reminders are deterministic jobs (D01) with escalation, never ad-hoc agent loops.
- **REQ-COL-016** [P1|S3|T] Agent-authored messages are labeled as agent-generated with the responsible agent and policy basis.
