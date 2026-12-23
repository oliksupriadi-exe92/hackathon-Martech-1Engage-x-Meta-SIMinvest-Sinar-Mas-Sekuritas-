/** Custom hooks for API data fetching */

import { useState, useEffect, useCallback } from 'react';
import { api } from '@/services/api';
import type {
  ApplicantFilterParams,
} from '@/types/api';

/** Generic hook for async data fetching */
function useAsync<T>(fetchFn: () => Promise<T>, deps: unknown[] = []) {
  const [data, setData] = useState<T | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<Error | null>(null);

  const execute = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const result = await fetchFn();
      setData(result);
    } catch (err) {
      setError(err instanceof Error ? err : new Error('Unknown error'));
    } finally {
      setLoading(false);
    }
  }, deps);

  useEffect(() => {
    execute();
  }, [execute]);

  return { data, loading, error, refetch: execute };
}

/** Hook for applicants list */
export function useApplicants(params?: ApplicantFilterParams) {
  return useAsync(
    () => api.getApplicants(params),
    [params?.status, params?.reason_code, params?.recovery_state, params?.fraud_risk, params?.priority, params?.search, params?.limit, params?.offset]
  );
}

/** Hook for applicant detail */
export function useApplicantDetail(id: string | null) {
  return useAsync(
    () => id ? api.getApplicantDetail(id) : Promise.resolve(null),
    [id]
  );
}

/** Hook for recovery case detail */
export function useRecoveryCase(caseId: string | null) {
  return useAsync(
    () => caseId ? api.getRecoveryCase(caseId) : Promise.resolve(null),
    [caseId]
  );
}

/** Hook for funnel metrics */
export function useFunnelMetrics() {
  return useAsync(() => api.getFunnelMetrics(), []);
}

/** Hook for recovery queue summary */
export function useRecoveryQueueSummary() {
  return useAsync(() => api.getRecoveryQueueSummary(), []);
}

/** Hook for recovery status summary */
export function useRecoveryStatusSummary() {
  return useAsync(() => api.getRecoveryStatusSummary(), []);
}

/** Hook for impact report */
export function useImpactReport() {
  return useAsync(() => api.getImpactReport(), []);
}

/** Hook for simulator webhook */
export function useSimulatorWebhook() {
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<Error | null>(null);

  const execute = useCallback(async (data: Parameters<typeof api.simulatorWebhook>[0]) => {
    setLoading(true);
    setError(null);
    try {
      const result = await api.simulatorWebhook(data);
      return result;
    } catch (err) {
      const error = err instanceof Error ? err : new Error('Unknown error');
      setError(error);
      throw error;
    } finally {
      setLoading(false);
    }
  }, []);

  return { execute, loading, error };
}

/** Hook for auto process case */
export function useAutoProcessCase() {
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<Error | null>(null);

  const execute = useCallback(async (caseId: string) => {
    setLoading(true);
    setError(null);
    try {
      const result = await api.autoProcessCase(caseId);
      return result;
    } catch (err) {
      const error = err instanceof Error ? err : new Error('Unknown error');
      setError(error);
      throw error;
    } finally {
      setLoading(false);
    }
  }, []);

  return { execute, loading, error };
}

/** Hook for validate submission */
export function useValidateSubmission() {
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<Error | null>(null);

  const execute = useCallback(async (submissionId: string) => {
    setLoading(true);
    setError(null);
    try {
      const result = await api.validateSubmission(submissionId);
      return result;
    } catch (err) {
      const error = err instanceof Error ? err : new Error('Unknown error');
      setError(error);
      throw error;
    } finally {
      setLoading(false);
    }
  }, []);

  return { execute, loading, error };
}

/** Hook for escalate case */
export function useEscalateCase() {
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<Error | null>(null);

  const execute = useCallback(async (caseId: string, reason: string) => {
    setLoading(true);
    setError(null);
    try {
      const result = await api.escalateCase(caseId, { reason });
      return result;
    } catch (err) {
      const error = err instanceof Error ? err : new Error('Unknown error');
      setError(error);
      throw error;
    } finally {
      setLoading(false);
    }
  }, []);

  return { execute, loading, error };
}

/** Hook for staff decision */
export function useStaffDecision() {
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<Error | null>(null);

  const execute = useCallback(async (caseId: string, decision: Parameters<typeof api.staffDecision>[1]) => {
    setLoading(true);
    setError(null);
    try {
      const result = await api.staffDecision(caseId, decision);
      return result;
    } catch (err) {
      const error = err instanceof Error ? err : new Error('Unknown error');
      setError(error);
      throw error;
    } finally {
      setLoading(false);
    }
  }, []);

  return { execute, loading, error };
}

/** Hook for take over case */
export function useTakeOverCase() {
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<Error | null>(null);

  const execute = useCallback(async (caseId: string, staffId: string) => {
    setLoading(true);
    setError(null);
    try {
      const result = await api.takeOverCase(caseId, { staff_id: staffId });
      return result;
    } catch (err) {
      const error = err instanceof Error ? err : new Error('Unknown error');
      setError(error);
      throw error;
    } finally {
      setLoading(false);
    }
  }, []);

  return { execute, loading, error };
}

/** Hook for KYC resubmission */
export function useKYCResubmission() {
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<Error | null>(null);

  const execute = useCallback(async (applicantId: string, data: Parameters<typeof api.submitKYCResubmission>[1]) => {
    setLoading(true);
    setError(null);
    try {
      const result = await api.submitKYCResubmission(applicantId, data);
      return result;
    } catch (err) {
      const error = err instanceof Error ? err : new Error('Unknown error');
      setError(error);
      throw error;
    } finally {
      setLoading(false);
    }
  }, []);

  return { execute, loading, error };
}

/** Hook for send message */
export function useSendMessage() {
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<Error | null>(null);

  const execute = useCallback(async (caseId: string, data: Parameters<typeof api.sendMessage>[1]) => {
    setLoading(true);
    setError(null);
    try {
      const result = await api.sendMessage(caseId, data);
      return result;
    } catch (err) {
      const error = err instanceof Error ? err : new Error('Unknown error');
      setError(error);
      throw error;
    } finally {
      setLoading(false);
    }
  }, []);

  return { execute, loading, error };
}

/** Hook for recovery queue */
export function useRecoveryQueue() {
  return useAsync(() => api.getRecoveryQueue(), []);
}

/** Hook for recovery cases list */
export function useRecoveryCases() {
  return useAsync(() => api.getRecoveryCases(), []);
}

/** Hook for funnel comparison */
export function useFunnelComparison(params?: { beforeDate?: string; afterDate?: string }) {
  return useAsync(() => api.getFunnelComparison(params), [params?.beforeDate, params?.afterDate]);
}

/** Hook for reset data demo (mengembalikan seed ke kondisi awal) */
export function useDemoReset() {
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<Error | null>(null);

  const execute = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const result = await api.resetDemoData();
      return result;
    } catch (err) {
      const error = err instanceof Error ? err : new Error('Unknown error');
      setError(error);
      throw error;
    } finally {
      setLoading(false);
    }
  }, []);

  return { execute, loading, error };
}

/** Hook for simulator classify */
export function useSimulatorClassify() {
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<Error | null>(null);

  const execute = useCallback(async (data: { applicant_id: string }) => {
    setLoading(true);
    setError(null);
    try {
      const result = await api.simulateClassify(data.applicant_id);
      return result;
    } catch (err) {
      const error = err instanceof Error ? err : new Error('Unknown error');
      setError(error);
      throw error;
    } finally {
      setLoading(false);
    }
  }, []);

  return { execute, loading, error };
}

/** Hook for simulator fraud check — aliased to auto-process (no standalone fraud endpoint). */
export function useSimulatorFraud() {
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<Error | null>(null);

  const execute = useCallback(async (data: { caseId: string }) => {
    setLoading(true);
    setError(null);
    try {
      const result = await api.autoProcessCase(data.caseId);
      return result;
    } catch (err) {
      const error = err instanceof Error ? err : new Error('Unknown error');
      setError(error);
      throw error;
    } finally {
      setLoading(false);
    }
  }, []);

  return { execute, loading, error };
}

/** Hook for simulator orchestrate — aliased to auto-process case. */
export function useSimulatorOrchestrate() {
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<Error | null>(null);

  const execute = useCallback(async (data: { caseId: string }) => {
    setLoading(true);
    setError(null);
    try {
      const result = await api.autoProcessCase(data.caseId);
      return result;
    } catch (err) {
      const error = err instanceof Error ? err : new Error('Unknown error');
      setError(error);
      throw error;
    } finally {
      setLoading(false);
    }
  }, []);

  return { execute, loading, error };
}