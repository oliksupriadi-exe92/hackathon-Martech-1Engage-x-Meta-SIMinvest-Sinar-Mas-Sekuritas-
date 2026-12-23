/** Cases List Page */

import { useState, useMemo, useCallback } from 'react';
import { useNavigate } from 'react-router-dom';
import { SimulationBanner, CaseTable } from '@/components/common';
import { Card, CardContent } from '@/components/ui/Card';
import { Button } from '@/components/ui/Button';
import { Input } from '@/components/ui/Input';
import { Select } from '@/components/ui/Select';
import { useApplicants } from '@/hooks/useApi';
import {
  getRecoveryStateLabel,
  getPriorityLabel,
  getRiskLabel,
  getApplicantStatusLabel,
  getReasonCodeLabel,
} from '@/utils/helpers';
import type {
  ApplicantFilterParams,
  ApplicantStatus,
  RecoveryState,
  Priority,
  FraudRisk,
  ReasonCode,
} from '@/types/api';
import { Search, Filter, X, ChevronLeft, ChevronRight } from 'lucide-react';

const RECOVERY_STATES: RecoveryState[] = [
  'detected', 'agent_contacted', 'guided_resubmission', 'awaiting_resubmission', 'revalidation_pending',
  'funding_guidance', 'first_transaction_pending', 'human_review', 'resolved', 'opted_out',
];
const APPLICANT_STATUSES: ApplicantStatus[] = [
  'registered', 'kyc_started', 'kyc_completed', 'kyc_approved', 'kyc_rejected',
  'first_transaction_pending', 'first_transaction_completed', 'opted_out',
];
const REASON_CODES: ReasonCode[] = [
  'KTP_BLURRY', 'SELFIE_BLURRY', 'NPWP_MISMATCH', 'BANK_INFO_MISMATCH',
  'KYC_STUCK', 'APPROVED_NO_FUNDING', 'FUNDED_NO_FIRST_TRANSACTION',
];
const PRIORITIES: Priority[] = ['P0', 'P1', 'P2', 'P3'];
const RISK_LEVELS: FraudRisk[] = ['low', 'medium', 'high'];

const PAGE_LIMIT = 10;

export function Cases() {
  const navigate = useNavigate();
  const [searchFilter, setSearchFilter] = useState('');
  const [statusFilter, setStatusFilter] = useState<ApplicantStatus | 'all'>('all');
  const [reasonFilter, setReasonFilter] = useState<ReasonCode | 'all'>('all');
  const [stateFilter, setStateFilter] = useState<RecoveryState | 'all'>('all');
  const [priorityFilter, setPriorityFilter] = useState<Priority | 'all'>('all');
  const [riskFilter, setRiskFilter] = useState<FraudRisk | 'all'>('all');
  const [page, setPage] = useState(1);

  const params: ApplicantFilterParams = useMemo(() => ({
    search: searchFilter || undefined,
    status: statusFilter === 'all' ? undefined : statusFilter,
    reason_code: reasonFilter === 'all' ? undefined : reasonFilter,
    recovery_state: stateFilter === 'all' ? undefined : stateFilter,
    priority: priorityFilter === 'all' ? undefined : priorityFilter,
    fraud_risk: riskFilter === 'all' ? undefined : riskFilter,
    limit: PAGE_LIMIT,
    offset: (page - 1) * PAGE_LIMIT,
  }), [
    searchFilter, statusFilter, reasonFilter, stateFilter, priorityFilter, riskFilter, page,
  ]);

  const { data: applicants, loading, error, refetch } = useApplicants(params);
  const items = applicants?.items ?? [];
  const total = applicants?.total ?? 0;
  const totalPages = Math.max(1, Math.ceil(total / PAGE_LIMIT));
  const from = items.length > 0 ? (page - 1) * PAGE_LIMIT + 1 : 0;
  const to = Math.min(from + items.length - 1, total);

  const activeFilters: string[] = useMemo(() => {
    const filters: string[] = [];
    if (statusFilter !== 'all') filters.push(`Status: ${getApplicantStatusLabel(statusFilter)}`);
    if (reasonFilter !== 'all') filters.push(`Alasan: ${getReasonCodeLabel(reasonFilter)}`);
    if (stateFilter !== 'all') filters.push(`Recovery State: ${getRecoveryStateLabel(stateFilter)}`);
    if (priorityFilter !== 'all') filters.push(`Prioritas: ${getPriorityLabel(priorityFilter)}`);
    if (riskFilter !== 'all') filters.push(`Risiko: ${getRiskLabel(riskFilter)}`);
    return filters;
  }, [statusFilter, reasonFilter, stateFilter, priorityFilter, riskFilter]);

  const resetFilters = useCallback(() => {
    setSearchFilter('');
    setStatusFilter('all');
    setReasonFilter('all');
    setStateFilter('all');
    setPriorityFilter('all');
    setRiskFilter('all');
    setPage(1);
  }, []);

  if (error) {
    return (
      <div className="space-y-4">
        <SimulationBanner />
        <div className="text-center py-12">
          <p className="text-red-600">Gagal memuat data kasus</p>
          <p className="text-slate-500 mt-1">{error.message}</p>
          <Button variant="primary" onClick={refetch} className="mt-4">Coba Lagi</Button>
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Daftar Kasus Recovery</h1>
          <p className="text-slate-500 mt-1">
            Menampilkan {from}—{to} dari {total} pendaftar
          </p>
        </div>
        <Button variant="secondary" onClick={refetch} disabled={loading} leftIcon={<Filter className="h-4 w-4" />}>
          Refresh
        </Button>
      </div>

      <SimulationBanner />

      {/* Filters */}
      <Card variant="elevated" padding="lg">
        <div className="flex flex-col sm:flex-row gap-4">
          <div className="relative flex-1 max-w-md">
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-slate-400" />
            <Input
              placeholder="Cari nama, email, atau ID..."
              value={searchFilter}
              onChange={(e) => setSearchFilter(e.target.value)}
              className="pl-10"
            />
          </div>
          <div className="flex flex-wrap gap-3">
            <Select
              value={statusFilter}
              onChange={(e) => { setStatusFilter(e.target.value as ApplicantStatus | 'all'); setPage(1); }}
              options={[
                { value: 'all', label: 'Semua Status' },
                ...APPLICANT_STATUSES.map(s => ({ value: s, label: getApplicantStatusLabel(s) })),
              ]}
              className="w-48"
            />
            <Select
              value={reasonFilter}
              onChange={(e) => { setReasonFilter(e.target.value as ReasonCode | 'all'); setPage(1); }}
              options={[
                { value: 'all', label: 'Semua Alasan' },
                ...REASON_CODES.map(r => ({ value: r, label: getReasonCodeLabel(r) })),
              ]}
              className="w-44"
            />
            <Select
              value={stateFilter}
              onChange={(e) => { setStateFilter(e.target.value as RecoveryState | 'all'); setPage(1); }}
              options={[
                { value: 'all', label: 'Semua Recovery State' },
                ...RECOVERY_STATES.map(s => ({ value: s, label: getRecoveryStateLabel(s) })),
              ]}
              className="w-48"
            />
            <Select
              value={priorityFilter}
              onChange={(e) => { setPriorityFilter(e.target.value as Priority | 'all'); setPage(1); }}
              options={[
                { value: 'all', label: 'Semua Prioritas' },
                ...PRIORITIES.map(p => ({ value: p, label: getPriorityLabel(p) })),
              ]}
              className="w-40"
            />
            <Select
              value={riskFilter}
              onChange={(e) => { setRiskFilter(e.target.value as FraudRisk | 'all'); setPage(1); }}
              options={[
                { value: 'all', label: 'Semua Risiko' },
                ...RISK_LEVELS.map(r => ({ value: r, label: getRiskLabel(r) })),
              ]}
              className="w-40"
            />
            <Button variant="outline" size="sm" onClick={resetFilters} disabled={activeFilters.length === 0}>
              Reset
            </Button>
          </div>
        </div>

        {activeFilters.length > 0 && (
          <div className="mt-4 flex flex-wrap gap-2">
            {activeFilters.map((filter, i) => (
              <span key={i} className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-xs font-medium bg-brand-100 text-brand-700 border border-brand-200">
                {filter}
                <button
                  onClick={() => {
                    if (filter.startsWith('Status:')) setStatusFilter('all');
                    else if (filter.startsWith('Alasan:')) setReasonFilter('all');
                    else if (filter.startsWith('Recovery State:')) setStateFilter('all');
                    else if (filter.startsWith('Prioritas:')) setPriorityFilter('all');
                    else if (filter.startsWith('Risiko:')) setRiskFilter('all');
                    setPage(1);
                  }}
                  className="ml-1 hover:text-brand-900"
                >
                  <X className="h-3 w-3" />
                </button>
              </span>
            ))}
          </div>
        )}
      </Card>

      {/* Table */}
      <Card variant="elevated">
        <CardContent className="p-0">
          <CaseTable
            rows={items}
            loading={loading}
            onRowClick={(applicant) => {
              navigate(`/cases/${applicant.id}`);
            }}
          />
        </CardContent>
      </Card>

      {/* Pagination */}
      <div className="flex items-center justify-between sm:justify-end gap-2">
        <div className="text-xs text-slate-500">
          Halaman {page} dari {totalPages}
        </div>
        <div className="flex items-center gap-1">
          <Button
            variant="outline"
            size="sm"
            disabled={page === 1 || loading}
            onClick={() => setPage(page - 1)}
            leftIcon={<ChevronLeft className="h-4 w-4" />}
          >
            Sebelumnya
          </Button>
          <Button
            variant="outline"
            size="sm"
            disabled={page === totalPages || loading || items.length === 0}
            onClick={() => setPage(page + 1)}
            rightIcon={<ChevronRight className="h-4 w-4" />}
          >
            Selanjutnya
          </Button>
        </div>
      </div>

      {items.length === 0 && !loading && (
        <div className="text-center py-12">
          <p className="text-slate-500">Tidak ada kasus yang cocok dengan filter</p>
        </div>
      )}
    </div>
  );
}
