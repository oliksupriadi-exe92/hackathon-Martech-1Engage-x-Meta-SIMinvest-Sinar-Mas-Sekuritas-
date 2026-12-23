/** Type definitions matching backend API schemas (snake_case as per API_DATABASE.md) */

/** User roles */
export type UserRole = 'investment_user' | 'cs_kyc_staff' | 'admin_marketing';

/** Applicant status */
export type ApplicantStatus =
  | 'registered'
  | 'kyc_started'
  | 'kyc_completed'
  | 'kyc_approved'
  | 'kyc_rejected'
  | 'first_transaction_pending'
  | 'first_transaction_completed'
  | 'opted_out';

/** Recovery case state (kanonik) */
export type RecoveryState =
  | 'detected'
  | 'agent_contacted'
  | 'guided_resubmission'
  | 'awaiting_resubmission'
  | 'revalidation_pending'
  | 'funding_guidance'
  | 'first_transaction_pending'
  | 'human_review'
  | 'resolved'
  | 'opted_out';

/** Priority */
export type Priority = 'P0' | 'P1' | 'P2' | 'P3';

/** Fraud Risk */
export type FraudRisk = 'low' | 'medium' | 'high';

/** Reason Code */
export type ReasonCode =
  | 'KTP_BLURRY'
  | 'SELFIE_BLURRY'
  | 'NPWP_MISMATCH'
  | 'BANK_INFO_MISMATCH'
  | 'KYC_STUCK'
  | 'APPROVED_NO_FUNDING'
  | 'FUNDED_NO_FIRST_TRANSACTION';

/** Funnel Event Names */
export type FunnelEventName =
  | 'install'
  | 'homepage_visit'
  | 'kyc_started'
  | 'kyc_step_completed'
  | 'kyc_submitted'
  | 'kyc_completed'
  | 'kyc_approved'
  | 'kyc_rejected'
  | 'recovery_started'
  | 'kyc_resubmitted'
  | 'human_review_started'
  | 'funding_started'
  | 'funding_completed'
  | 'first_transaction_completed';

/** Funnel Event Source */
export type FunnelEventSource = 'app' | 'web' | 'simulator' | 'staff';

/** Value State for funnel */
export type ValueState = 'available' | 'unavailable';

/** Funnel Stage */
export interface FunnelStage {
  name: string;
  count: number | null;
  value_state: ValueState;
  denominator: number | null;
  rate: number | null;
}

/** Funnel Metrics Response */
export interface FunnelMetricsResponse {
  stages: FunnelStage[];
  overall_conversion_rate: number | null;
  kyc_completion_rate: number | null;
  recovery_rate: number | null;
  first_transaction_rate: number | null;
  cac_per_user: number | null;
  is_simulation: boolean;
}

/** Applicant List Item */
export interface ApplicantListItem {
  id: string;
  external_ref: string;
  full_name: string;
  email: string;
  phone: string;
  status: ApplicantStatus;
  recovery_case_id: string | null;
  recovery_case_ref: string | null;
  recovery_state: RecoveryState | null;
  reason_code: ReasonCode | null;
  fraud_risk: FraudRisk | null;
  priority: Priority | null;
  created_at: string;
  updated_at: string;
}

/** Applicant Filter Params */
export interface ApplicantFilterParams {
  status?: ApplicantStatus;
  reason_code?: ReasonCode;
  recovery_state?: RecoveryState;
  fraud_risk?: FraudRisk;
  priority?: Priority;
  search?: string;
  limit?: number;
  offset?: number;
}

/** Applicants List Response */
export interface ApplicantsListResponse {
  items: ApplicantListItem[];
  total: number;
  limit: number;
  offset: number;
}

/** Applicant Detail */
export interface ApplicantDetail {
  id: string;
  external_ref: string;
  full_name: string;
  email: string;
  phone: string;
  status: ApplicantStatus;
  date_of_birth: string | null;
  npwp: string | null;
  bank_account: string | null;
  device_id: string | null;
  created_at: string;
  updated_at: string;
  recovery_case: RecoveryCaseSummary | null;
  kyc_submissions: KYCSubmission[];
  funnel_events: FunnelEvent[];
  consents: Consent[];
}

/** Recovery Case Summary */
export interface RecoveryCaseSummary {
  id: string;
  case_ref: string;
  state: RecoveryState;
  reason_code: ReasonCode | null;
  priority: Priority;
  fraud_risk: FraudRisk | null;
  recovery_score: number | null;
  created_at: string;
  updated_at: string;
}

/** KYC Submission */
export interface KYCSubmission {
  id: string;
  applicant_id: string;
  attempt_number: number;
  status: 'pending' | 'approved' | 'rejected' | 'resubmitted';
  reason_code: ReasonCode | null;
  document_quality: string | null;
  document_type: string | null;
  submitted_at: string;
  validated_at: string | null;
  validation_result: 'passed' | 'failed' | null;
}

/** Funnel Event */
export interface FunnelEvent {
  id: string;
  applicant_id: string;
  event_name: FunnelEventName;
  source: FunnelEventSource;
  event_data: Record<string, unknown>;
  event_timestamp: string;
  idempotency_key: string | null;
  created_at: string;
}

/** Consent */
export interface Consent {
  id: string;
  applicant_id: string;
  channel: 'whatsapp' | 'email' | 'push';
  consent_given: boolean;
  consent_type: 'marketing' | 'transactional' | 'recovery';
  granted_at: string | null;
  revoked_at: string | null;
}

/** Recovery Case Detail (full) */
export interface RecoveryCaseDetail {
  id: string;
  case_ref: string;
  applicant: ApplicantListItem;
  state: RecoveryState;
  reason_code: ReasonCode | null;
  priority: Priority;
  fraud_risk: FraudRisk | null;
  recovery_score: number | null;
  score_components: ScoreComponents | null;
  kyc_classification: KYCClassification | null;
  fraud_assessment: FraudAssessment | null;
  conversation: Conversation | null;
  messages: WhatsAppMessage[];
  recovery_actions: RecoveryAction[];
  audit_logs: AuditLog[];
  funnel_events?: FunnelEvent[];
  created_at: string;
  updated_at: string;
}

/** Score Components */
export interface ScoreComponents {
  base_reason_recoverability: number;
  user_engagement_signal: number;
  data_completeness_signal: number;
  model_recovery_probability: number;
}

/** KYC Classification */
export interface KYCClassification {
  applicant_id: string;
  reason_code: ReasonCode;
  reason_label: string;
  source: string;
  last_known_step: string | null;
  recommended_action: string;
  confidence: number;
  is_simulation: boolean;
}

/** Fraud Assessment */
export interface FraudAssessment {
  applicant_id: string;
  classification: 'correctable_data_issue' | 'possible_identity_fraud_indicator' | 'needs_more_information';
  fraud_trigger_code: string | null;
  fraud_risk: FraudRisk;
  signals: FraudSignal[];
  next_action: 'automatic_recovery' | 'needs_human_review' | 'request_human';
  rule_version: string;
  model_name: string | null;
  model_version: string | null;
  feature_version: string | null;
  checked_at: string;
  is_simulation: boolean;
}

/** Fraud Signal */
export interface FraudSignal {
  code: string;
  description: string;
  source: string;
  severity: 'info' | 'warning' | 'critical';
}

/** Conversation */
export interface Conversation {
  id: string;
  external_ref: string;
  status: 'active' | 'closed' | 'escalated';
  created_at: string;
  updated_at: string;
}

/** WhatsApp Message */
export interface WhatsAppMessage {
  id: string;
  conversation_id: string;
  direction: 'inbound' | 'outbound';
  sender_type: 'applicant' | 'agent' | 'staff' | 'system';
  content: string;
  template_key: string | null;
  delivery_status: 'simulated' | 'sent' | 'delivered' | 'failed';
  sent_at: string;
  is_internal: boolean;
  metadata: Record<string, unknown>;
}

/** Recovery Action */
export interface RecoveryAction {
  id: string;
  recovery_case_id: string;
  action_type: string;
  actor_type: 'system' | 'agent' | 'staff' | 'applicant';
  actor_id: string | null;
  description: string;
  metadata: Record<string, unknown>;
  created_at: string;
}

/** Audit Log */
export interface AuditLog {
  id: string;
  recovery_case_id: string | null;
  applicant_id: string | null;
  action: string;
  actor_type: 'system' | 'agent' | 'staff' | 'applicant';
  actor_id: string | null;
  old_value: Record<string, unknown> | null;
  new_value: Record<string, unknown> | null;
  description: string;
  created_at: string;
}

/** Dashboard Recovery Queue Summary */
export interface RecoveryQueueSummary {
  P0: number;
  P1: number;
  P2: number;
  P3: number;
  total: number;
  is_simulation: boolean;
}

/** Dashboard Recovery Status Summary */
export interface RecoveryStatusSummary {
  ktp_blurry: number;
  npwp_mismatch: number;
  approved_no_funding: number;
  human_review: number;
  total_cases: number;
  is_simulation: boolean;
}

/** Impact Metric */
export interface ImpactMetric {
  title: string;
  before: string | number;
  after: string | number;
  numerator: number | null;
  denominator: number | null;
  label: 'brief' | 'seed' | 'deskriptif simulasi' | 'asumsi';
  is_simulation: boolean;
}

/** Impact Report Response */
export interface ImpactReportResponse {
  metrics: ImpactMetric[];
  baseline_cohort: string;
  recovery_cohort: string;
  generated_at: string;
  is_simulation: boolean;
  total_recovered?: number;
  recovery_rate?: number;
  first_transactions?: number;
  estimated_revenue_recovery?: number;
  by_reason?: Array<{ reason: string; total: number; recovered: number; rate: number }>;
  by_priority?: Array<{ priority: string; total: number; recovered: number; avg_time: number }>;
  by_fraud_risk?: Array<{ risk: 'low' | 'medium' | 'high'; total: number; recovered: number }>;
}

/** Funnel Comparison */
export interface FunnelComparison {
  before: {
    funnel_stages: FunnelStage[];
    kyc_completion_rate: number;
    recovery_rate: number;
    first_transaction_rate: number;
  };
  after: {
    funnel_stages: FunnelStage[];
    kyc_completion_rate: number;
    recovery_rate: number;
    first_transaction_rate: number;
  };
}

/** Recovery Case (for queue display) */
export interface RecoveryQueueItem {
  case_id: string;
  applicant_name: string;
  applicant_email: string;
  recovery_state: RecoveryState;
  priority: Priority;
  fraud_risk: FraudRisk;
  reason_codes: ReasonCode[];
  recovery_score: number | null;
  next_action: string | null;
  fraud_score: number | null;
  created_at: string;
}

/** Recovery Case (full) */
export interface RecoveryCase {
  id: string;
  applicant_id: string;
  case_ref: string;
  state: RecoveryState;
  reason_codes: ReasonCode[];
  reason_labels: string[];
  priority: Priority;
  fraud_risk: FraudRisk;
  fraud_trigger_codes: string[];
  fraud_score: number | null;
  fraud_details: any;
  recovery_score: number | null;
  recovery_score_components: {
    model_recovery_probability: number;
    fraud_risk_penalty: number;
    document_completeness: number;
    time_since_rejection: number;
    channel_engagement: number;
  } | null;
  next_action: string | null;
  recovery_actions: RecoveryAction[];
  whatsapp_conversation: {
    id: string;
    external_ref: string;
    messages: WhatsAppMessage[];
  } | null;
  funnel_events: FunnelEvent[];
  created_at: string;
  updated_at: string;
}

/** Applicant (alias for ApplicantListItem for convenience) */
export type Applicant = ApplicantListItem;

/** Simulator Webhook Event Type */
export type SimulatorWebhookEventType =
  | 'message_received'
  | 'button_clicked'
  | 'document_uploaded'
  | 'opt_out';

/** Simulator Webhook Request */
export interface SimulatorWebhookRequest {
  event_id: string;
  idempotency_key: string;
  channel: 'whatsapp_simulator' | 'whatsapp_business_assumption';
  event_type: SimulatorWebhookEventType;
  conversation_id: string;
  applicant_id: string;
  payload: Record<string, unknown>;
  occurred_at: string;
}

/** Simulator Webhook Response */
export interface SimulatorWebhookResponse {
  event_id: string;
  accepted: boolean;
  case_id: string | null;
  case_state: string | null;
  next_action: string | null;
  is_simulation: boolean;
}

/** Agent Response */
export interface AgentResponse {
  message: string;
  action: 'resubmit_document' | 'funding_guidance' | 'first_transaction_guidance' | 'request_human' | 'opt_out' | 'none';
  needs_human: boolean;
  is_simulation: boolean;
}

/** KYC Resubmission Request */
export interface KYCResubmissionRequest {
  document_type: 'ktp' | 'selfie' | 'npwp' | 'bank_statement';
  file_ref: string;
  quality_check: 'blurry' | 'clear';
}

/** KYC Resubmission Response */
export interface KYCResubmissionResponse {
  submission_id: string;
  status: 'pending' | 'validated' | 'rejected';
  message: string;
}

/** Validation Response */
export interface ValidationResponse {
  submission_id: string;
  result: 'passed' | 'failed';
  reason_code: ReasonCode | null;
  next_action: string;
  message: string;
}

/** Escalate Request */
export interface EscalateRequest {
  reason: string;
}

/** Escalate Response */
export interface EscalateResponse {
  success: boolean;
  case_id: string;
  new_state: RecoveryState;
  message: string;
}

/** Staff Decision Request */
export interface StaffDecisionRequest {
  decision: 'approve_recovery' | 'request_more_info' | 'close_case' | 'allow_recovery';
  note: string;
}

/** Staff Decision Response */
export interface StaffDecisionResponse {
  success: boolean;
  case_id: string;
  new_state: RecoveryState;
  message: string;
}

/** Take Over Request */
export interface TakeOverRequest {
  staff_id: string;
}

/** Take Over Response */
export interface TakeOverResponse {
  success: boolean;
  case_id: string;
  assigned_staff_id: string;
  message: string;
}