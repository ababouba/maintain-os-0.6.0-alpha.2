# 12 — Domain Model: Bounded Contexts, Entity Catalog, Identity, Time, State Machines

The entity catalog follows the source reference §16, extended with the industrial data spine, agents, and collaboration. Names are canonical; DDL lives in `contracts/sql/`.

## 1. Bounded contexts (ownership)
Assets; Reliability; Programs (PM); Demand; Orders; Planning; Field; Inventory and Procurement (ERP-owned where integrated); Workforce; Quality; Safety; Signals and Conditions; Analytics; Collaboration; Knowledge; Agents; Finance views; Platform. A context owns its entities and is the only writer.

## 2. Entity catalog

**Organization and location**: Organization/LegalEntity, BusinessUnit, Site/Plant, Department, WorkCenter, FunctionalLocation, LocationHierarchyRelation, OperatingArea/ProcessSystem.

**Asset and configuration**: Asset/Equipment, AssetClass/EquipmentType, AssetAttributeDefinition, AssetAttributeValue, AssetComponent, EquipmentBOM, AssetInstallationHistory, AssetMovementHistory, AssetConfigurationRevision, EngineeringChange/MOC, AssetDocumentLink, AssetWarranty, AssetCriticalityAssessment, TechnicalAssetFinancialAssetLink, Meter/Counter, MeasurementPoint, MeasurementReading.

**Reliability**: AssetFunction, FunctionalFailure, FailureMode, FailureMechanism, FailureCause, FailureEffect, FailureConsequence, FailureEvent, FailureCodeSet/TaxonomyVersion, FMEARecord/FMECARecord, RCMAnalysis, MaintenanceStrategy, MaintenanceTaskRecommendation, RCARecord, CorrectiveAction, ReliabilityReview.

**Maintenance programs**: MaintenanceProgram, MaintenancePlan, MaintenancePlanItem, MaintenanceStrategyPackage, JobPlan/TaskList, JobPlanRevision, JobPlanOperation, JobPlanMaterial, JobPlanTool, JobPlanSkillRequirement, MaintenanceRound/Route, MaintenanceScheduleLine/ForecastOccurrence, MaintenanceWindow.

**Work management**: WorkDemand, MaintenanceRequest, MaintenanceNotification/Finding, ConditionEvent, WorkOrder, WorkOrderSourceLink, WorkOrderOperation, OperationDependency, WorkPackage, WorkPriorityAssessment, WorkStatusHistory, WorkApproval, WorkDeferral, WorkCompletionRecord, WorkDowntimeLink.

**Resources, materials, services**: WorkerReference, Skill/Competency, WorkerCompetency, Authorization/Certification, WorkAssignment, LaborConfirmation, Tool/TestEquipmentReference, ToolReservation, MaterialRequirement, MaterialReservationReference, MaterialIssueReference, MaterialReturnReference, RepairableItem/RotableRecord, RepairLoopRecord, Contractor/ServiceProviderReference, ExternalServiceRequirement, ServiceAcceptanceReference.

**Safety and quality**: RiskAssessmentReference, PermitReference, Isolation/LOTOReference, SafetyCheck, InspectionPlan, InspectionResult, MeasurementResult, CalibrationRecord, NonconformanceReference, QualityHoldPoint, TestRecord, ReturnToServiceApproval.

**Cost and performance**: WorkCostEstimate, WorkCostTransactionReference, CostAllocationReference, BudgetReference, DowntimeEvent, ProductionLossReference, KPIDefinition/Version, KPIResult/Snapshot, ReliabilityMetric.

**Shared support**: DataQualityIssue, AuditEvent, Document/DocumentRevision, Attachment/Media, User/Role/Permission, ApprovalRule, WorkflowDefinition/WorkflowVersion, CodeSet/CodeValue/Mapping, IntegrationMessage/Event, ExternalSystemReference, DataLineageRecord, RetentionPolicy.

**Industrial data spine (new)**: EdgeGateway, DataSource (OPC UA endpoint, Modbus device, MQTT topic space, historian), Sensor (physical device, type, calibration link), Tag, Signal, SignalBinding, SignalQualityState, OperatingRegime, ConditionIndicator, IndicatorDefinition, BaselineProfile, ThresholdProfile, ConditionModel/ModelVersion, ModelDeployment, SignalEvent, AlarmRecord (mirrored native alarm), EventIncident (grouped events), PLCStateSample, CounterSample, DriftReport.

**Agents and collaboration (new)**: Agent, AgentVersion, AgentRun, AgentStep, Tool, ToolCall, Proposal, ProposalDecision, Delegation, AutonomyPolicy, PolicyDecision, EvalScenario, EvalRun, PromptVersion, PlaybookVersion, MemoryEntry (with provenance), FeedbackRecord, ImprovementCandidate, PromotionRecord, ChatThread, ChatMessage, MessageCard, Notification, NotificationRule, NotificationBudget, Acknowledgement, EscalationPolicy, Channel, ChannelBinding.

**Extended disciplines (new)**: LubricationPoint, LubricantSpec, OilSample, OilAnalysisResult, EnergyMeter, EnergyReading, EnergyBaseline, OperatorCareChecklist, OperatorCareResult, WarrantyClaim, InspectionIntegrityProgram/RBIAssessment, ShutdownEvent, ShutdownScopeItem, SpatialObject, FloorPlan, TwinBinding.

## 3. Identity and time (source reference §16.11)
- Immutable internal id (UUIDv7) distinct from human-readable asset tag; natural keys are unique attributes, not primary keys.
- Event time vs record time; valid/effective time vs transaction time; current vs historical state; master definition vs operational snapshot.
- Bitemporal tables (`valid_from`, `valid_to`, `recorded_from`, `recorded_to`) for installation history, configuration revisions, strategies, criticality, signal bindings, thresholds, and agent policies.

## 4. Core relationship patterns
Location 1..n Equipment (effective-dated installation); Equipment 1..n Components; Equipment n..m Documents; AssetClass defines attribute sets and failure taxonomy; FailureMode belongs to Function and AssetClass; Strategy references FailureModes and yields PlanItems; PlanItem generates ScheduleLines; ScheduleLine becomes WorkOrder; Demand converts to WorkOrder with SourceLink; WorkOrder 1..n Operations; Operations reference JobPlan steps, materials, tools, skills, permits; Signal binds to Equipment/Component/MeasurementPoint through SignalBinding; ConditionEvent references Signals and IndicatorDefinitions and may link to Demand; Proposal references evidence (events, WOs, docs) and is decided by a human or policy; every mutation links AuditEvent.

## 5. State machines (separate machines, none universal; source reference §8.9)

Header (configurable): Draft, Awaiting approval, Approved, Planned, Ready for scheduling, Scheduled, Released, In progress, Work reported complete, Technically complete (pending financial closeout), Business closed, On hold, Cancelled, Rejected, Reopened. Each transition defines entry criteria, allowed roles, required evidence, side effects, reversal rules.

Other machines: Operation (Not started, In progress, Paused, Done, Skipped), Material transaction (Requested, Reserved, Issued, Returned, Consumed, Posted, Failed), Permit (Draft, Issued, Active, Suspended, Closed, Cancelled), Inspection (Planned, Due, In progress, Passed, Failed-disposition, Closed), Cost settlement (Open, Accrued, Posted, Reconciled, Failed), Demand (New, Screened, Converted, Deferred, Combined, Rejected), Proposal (Drafted, Pending review, Approved, Edited-approved, Rejected, Expired, Executed, Failed), Delegation (Active, Expired, Revoked), Signal quality (Good, Uncertain, Bad, Stale), ImprovementCandidate (Proposed, Evaluating, Shadow, Canary, Approved, Promoted, Rolled back, Rejected).

## 6. Requirements
- **REQ-PLT-020** [P0|S0|T] Entities shall use immutable UUIDv7 identifiers distinct from human-readable tags.
- **REQ-PLT-021** [P1|S1|T] Installation history, configuration revisions, strategies, criticality, bindings, and policies shall be bitemporal.
- **REQ-PLT-022** [P0|S1|T] Each state machine shall be declared as data (states, transitions, guards, roles, evidence, side effects) and executed by one deterministic engine; guards are unit-tested.
- **REQ-PLT-023** [P1|S1|T] Header states shall be configurable per tenant/site/work-order type without code changes, constrained by invariants in REQ-WOR-*.
- **REQ-PLT-024** [P1|S1|T] Corrections shall preserve old and new value, user, time, and reason.
- **REQ-PLT-025** [P2|S1|I] The entity catalog shall be reflected in `contracts/sql/` and OpenAPI schemas with traceable names.
