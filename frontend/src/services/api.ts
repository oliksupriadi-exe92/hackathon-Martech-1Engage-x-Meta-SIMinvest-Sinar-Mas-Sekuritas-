/** API service layer for backend communication */

import axios, { AxiosInstance, AxiosError } from 'axios';
import type {
  ApplicantFilterParams,
  ApplicantsListResponse,
  ApplicantDetail,
  RecoveryCaseDetail,
  FunnelMetricsResponse,
  RecoveryQueueSummary,
  RecoveryStatusSummary,
  ImpactReportResponse,
  SimulatorWebhookRequest,
  SimulatorWebhookResponse,
  KYCResubmissionRequest,
  KYCResubmissionResponse,
  ValidationResponse,
  EscalateRequest,
  EscalateResponse,
  StaffDecisionRequest,
  StaffDecisionResponse,
  TakeOverRequest,
  TakeOverResponse,
  AgentResponse,
} from '@/types/api';

/// <reference types="vite/client" />

declare global {
  interface ImportMetaEnv {
    readonly VITE_API_BASE_URL: string;
  }
  interface ImportMeta {
    readonly env: ImportMetaEnv;
  }
}

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || '/api/v1';

class ApiClient {
  private client: AxiosInstance;
  private role: string = 'cs_kyc_staff'; // default role

  constructor() {
    this.client = axios.create({
      baseURL: API_BASE_URL,
      timeout: 30000,
      headers: {
        'Content-Type': 'application/json',
      },
    });

    // Request interceptor to add role header
    this.client.interceptors.request.use((config) => {
      config.headers['X-Role'] = this.role;
      return config;
    });

    // Response interceptor for error handling
    this.client.interceptors.response.use(
      (response) => response,
      (error: AxiosError) => {
        console.error('API Error:', error.response?.status, error.response?.data);
        return Promise.reject(error);
      }
    );
  }

  setRole(role: string) {
    this.role = role;
  }

  // ========== Applicants ==========
  async getApplicants(params?: ApplicantFilterParams): Promise<ApplicantsListResponse> {
    const response = await this.client.get('/applicants', { params });
    return response.data;
  }

  async getApplicantDetail(id: string): Promise<ApplicantDetail> {
    const response = await this.client.get(`/applicants/${id}`);
    return response.data;
  }

  async submitKYCResubmission(applicantId: string, data: KYCResubmissionRequest): Promise<KYCResubmissionResponse> {
    const response = await this.client.post(`/applicants/${applicantId}/kyc/resubmissions`, data);
    return response.data;
  }

  async classifyKYC(applicantId: string, data: { reason_code?: string; document_quality?: string; document_type?: string }): Promise<unknown> {
    const response = await this.client.post(`/applicants/${applicantId}/classify`, data);
    return response.data;
  }

  async simulateClassify(applicantId: string): Promise<{ classification: string; reason_code: string; reason_label: string; recoverable: boolean; confidence: number }> {
    const response = await this.client.post(`/applicants/${applicantId}/classify`);
    return response.data;
  }

  async simulateOrchestrate(caseId: string): Promise<{ decision: any; agent_response: AgentResponse }> {
    const response = await this.client.post(`/simulator/auto-process/${caseId}`);
    return response.data;
  }

  // ========== Recovery Cases ==========
  async getRecoveryCase(caseId: string): Promise<RecoveryCaseDetail> {
    const response = await this.client.get(`/recovery-cases/${caseId}`);
    return response.data;
  }

  async getRecoveryCases(params?: { recovery_state?: string; priority?: string; fraud_risk?: string }): Promise<ApplicantsListResponse> {
    const response = await this.client.get('/applicants', { params: { recovery_state: params?.recovery_state, priority: params?.priority, fraud_risk: params?.fraud_risk } });
    return response.data;
  }

  async getRecoveryQueue(): Promise<RecoveryQueueSummary> {
    const response = await this.client.get('/dashboard/recovery-queue');
    return response.data;
  }

  async sendMessage(caseId: string, data: { sender_type: 'agent' | 'staff'; content: string; template_key?: string; idempotency_key?: string; message_type?: string }): Promise<{ message: string; response: unknown }> {
    const response = await this.client.post(`/recovery-cases/${caseId}/messages`, {
      ...data,
      message_type: data.message_type || 'text',
      idempotency_key: data.idempotency_key || generateIdempotencyKey('msg'),
    });
    return response.data;
  }

  async escalateCase(caseId: string, data: EscalateRequest): Promise<EscalateResponse> {
    const response = await this.client.post(`/recovery-cases/${caseId}/escalate`, data);
    return response.data;
  }

  async staffDecision(caseId: string, data: StaffDecisionRequest): Promise<StaffDecisionResponse> {
    const response = await this.client.post(`/recovery-cases/${caseId}/decision`, data);
    return response.data;
  }

  async takeOverCase(caseId: string, data: TakeOverRequest): Promise<TakeOverResponse> {
    const response = await this.client.post(`/recovery-cases/${caseId}/take-over`, data);
    return response.data;
  }

  // ========== Simulator ==========
  async simulatorWebhook(data: SimulatorWebhookRequest): Promise<SimulatorWebhookResponse> {
    const response = await this.client.post('/simulator/webhook', data);
    return response.data;
  }

  async autoProcessCase(caseId: string): Promise<{ decision: unknown; agent_response: AgentResponse }> {
    const response = await this.client.post(`/simulator/auto-process/${caseId}`);
    return response.data;
  }

  async validateSubmission(submissionId: string): Promise<ValidationResponse> {
    const response = await this.client.post(`/simulator/validate-submission/${submissionId}`);
    return response.data;
  }

  async simulateKYCRejected(applicantId: string, reasonCode: string): Promise<{ message: string }> {
    const response = await this.client.post(`/simulator/kyc-rejected/${applicantId}`, null, { params: { reason_code: reasonCode } });
    return response.data;
  }

  // ========== Dashboard ==========
  async getFunnelMetrics(): Promise<FunnelMetricsResponse> {
    const response = await this.client.get('/dashboard/funnel');
    return response.data;
  }

  async getRecoveryQueueSummary(): Promise<RecoveryQueueSummary> {
    const response = await this.client.get('/dashboard/recovery-queue');
    return response.data;
  }

  async getRecoveryStatusSummary(): Promise<RecoveryStatusSummary> {
    const response = await this.client.get('/dashboard/recovery-status');
    return response.data;
  }

  async getImpactReport(): Promise<ImpactReportResponse> {
    const response = await this.client.get('/dashboard/impact-report');
    return response.data;
  }

  async getFunnelComparison(params?: { beforeDate?: string; afterDate?: string }): Promise<{ funnel: FunnelMetricsResponse; impact: ImpactReportResponse }> {
    const [funnel, impact] = await Promise.all([
      this.client.get('/dashboard/funnel', { params }),
      this.client.get('/dashboard/impact-report'),
    ]);
    return { funnel: funnel.data, impact: impact.data };
  }

  // ========== Demo ==========
  async resetDemoData(): Promise<{ ok: boolean; message: string; is_simulation: boolean }> {
    const previousRole = this.role;
    this.role = 'admin_marketing'; // reset data demo hanya boleh dipanggil role admin
    try {
      const response = await this.client.post('/demo/reset');
      return response.data;
    } finally {
      this.role = previousRole;
    }
  }

  // ========== Funnel Events ==========
  async recordFunnelEvent(data: { applicant_id: string; event_name: string; source?: string; event_data?: Record<string, unknown>; idempotency_key: string }): Promise<{ event_id: string }> {
    await this.client.post('/simulator/webhook', {
      event_id: data.idempotency_key,
      idempotency_key: data.idempotency_key,
      channel: 'whatsapp_simulator',
      event_type: 'button_clicked',
      conversation_id: data.applicant_id,
      applicant_id: data.applicant_id,
      payload: data.event_data || {},
      occurred_at: new Date().toISOString(),
    });
    return { event_id: data.idempotency_key };
  }

  async getApplicantFunnelEvents(applicantId: string): Promise<{ events: unknown[] }> {
    const response = await this.client.get(`/applicants/${applicantId}/funnel-events`);
    return { events: response.data };
  }
}

export const api = new ApiClient();

// Helper to generate idempotency keys
export function generateIdempotencyKey(prefix: string): string {
  return `${prefix}_${Date.now()}_${Math.random().toString(36).slice(2, 11)}`;
}