/** Recovery Queue Page (Halaman 5) */
import { useState, useMemo, useCallback } from 'react';
import { SimulationBanner, RecoveryQueueTable, PriorityBadge, RiskBadge, ReasonTag, StaffDecisionModal } from '@/components/common';
import { Card, CardContent } from '@/components/ui/Card';
import { Button } from '@/components/ui/Button';
import { Input } from '@/components/ui/Input';
import { Select } from '@/components/ui/Select';
import { Modal, ModalHeader, ModalTitle, ModalContent, ModalFooter } from '@/components/ui/Modal';
import { useApplicants, useRecoveryQueueSummary, useTakeOverCase, useStaffDecision } from '@/hooks/useApi';
import {
  getRecoveryStateLabel,
  getReasonCodeLabel,
  getPriorityLabel,
  cn,
} from '@/utils/helpers';
import type { ApplicantFilterParams, ApplicantListItem, Priority, ReasonCode } from '@/types/api';
import { Filter, RefreshCw, Shield, AlertCircle, CheckCircle, XCircle, Info, X } from 'lucide-react';

const RECOVERY_STATE_HUMAN_REVIEW = 'human_review';
const PAGE_LIMIT = 10;

const PRIORITIES: Priority[] = ['P0', 'P1', 'P2', 'P3'];
const REASON_CODES: ReasonCode[] = [
  'KTP_BLURRY', 'SELFIE_BLURRY', 'NPWP_MISMATCH', 'BANK_INFO_MISMATCH',
  'KYC_STUCK', 'APPROVED_NO_FUNDING', 'FUNDED_NO_FIRST_TRANSACTION',
];

export function RecoveryQueue() {
  const [page, setPage] = useState(1);
  const [priorityFilter, setPriorityFilter] = useState<Priority | 'all'>('all');
  const [reasonFilter, setReasonFilter] = useState<ReasonCode | 'all'>('all');
  const [searchFilter, setSearchFilter] = useState('');
  const [takenFilter, setTakenFilter] = useState<'all' | 'belum'>('all');

  const [selectedApplicant, setSelectedApplicant] = useState<ApplicantListItem | null>(null);
  const [showDetail, setShowDetail] = useState(false);
  const [showStaffModal, setShowStaffModal] = useState(false);

  const params: ApplicantFilterParams = useMemo(() => ({
    recovery_state: RECOVERY_STATE_HUMAN_REVIEW,
    priority: priorityFilter === 'all' ? undefined : priorityFilter,
    reason_code: reasonFilter === 'all' ? undefined : reasonFilter,
    search: searchFilter || undefined,
    limit: PAGE_LIMIT,
    offset: (page - 1) * PAGE_LIMIT,
  }), [priorityFilter, reasonFilter, searchFilter, page]);

  const { data: applicants, loading, error, refetch } = useApplicants(params);
  const { data: summary } = useRecoveryQueueSummary();
  const { execute: takeOver, loading: takingOver } = useTakeOverCase();
  const { execute: staffDecisionExecute, loading: deciding } = useStaffDecision();

  const items = applicants?.items ?? [];
  const total = applicants?.total ?? 0;

  const filteredRows = useMemo(() => items, [items]);

  const resetFilters = useCallback(() => {
    setPriorityFilter('all');
    setReasonFilter('all');
    setSearchFilter('');
    setTakenFilter('all');
    setPage(1);
  }, []);

  const activeFilters: string[] = [];
  if (priorityFilter !== 'all') activeFilters.push(`Prioritas: ${getPriorityLabel(priorityFilter)}`);
  if (reasonFilter !== 'all') activeFilters.push(`Alasan: ${getReasonCodeLabel(reasonFilter)}`);
  if (takenFilter === 'belum') activeFilters.push('Belum diambil');

  const handleTakeOver = useCallback(async (applicant: ApplicantListItem) => {
    if (!applicant.recovery_case_id) return;
    try {
      await takeOver(applicant.recovery_case_id, 'staff_001');
      await refetch();
    } catch {
      // error logged by api interceptor
    }
  }, [takeOver, refetch]);

  const handleStaffDecision = useCallback(async (decision: 'approve_recovery' | 'request_more_info' | 'close_case' | 'allow_recovery', note: string) => {
    if (!selectedApplicant?.recovery_case_id) return;
    try {
      await staffDecisionExecute(selectedApplicant.recovery_case_id, { decision, note });
      setShowStaffModal(false);
      await refetch();
    } catch {
      // error logged by api interceptor
    }
  }, [selectedApplicant, staffDecisionExecute, refetch]);

  if (error) {
    return (
      <div className="space-y-4">
        <SimulationBanner />
        <div className="text-center py-12">
          <AlertCircle className="h-12 w-12 text-red-400 mx-auto mb-4" />
          <h3 className="text-lg font-medium text-slate-900">Gagal memuat antrian recovery</h3>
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
          <h1 className="text-2xl font-bold text-slate-900">Recovery Queue</h1>
          <p className="text-slate-500 mt-1">Antrian kasus recovery yang butuh ditangani staf</p>
        </div>
        <Button variant="secondary" onClick={refetch} disabled={loading || takingOver || deciding} leftIcon={<RefreshCw className="h-4 w-4" />}>
          Refresh
        </Button>
      </div>

      <SimulationBanner />

      {/* Summary Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-4">
        <Card variant="elevated">
          <CardContent className="p-4">
            <div className="flex items-start justify-between">
              <div>
                <p className="text-xs text-slate-500 uppercase tracking-wider mb-1">Total Antrian</p>
                <p className="text-2xl font-bold text-slate-900">{summary?.total || total}</p>
              </div>
              <div className="p-2 rounded-lg bg-brand-100 text-brand-600">
                <Shield className="h-5 w-5" />
              </div>
            </div>
          </CardContent>
        </Card>
        <Card variant="elevated">
          <CardContent className="p-4">
            <div className="flex items-start justify-between">
              <div>
                <p className="text-xs text-slate-500 uppercase tracking-wider mb-1">P0 (Kritis)</p>
                <p className="text-2xl font-bold text-slate-900">{summary?.P0 || 0}</p>
              </div>
              <div className="p-2 rounded-lg bg-red-100 text-red-600">
                <AlertCircle className="h-5 w-5" />
              </div>
            </div>
          </CardContent>
        </Card>
        <Card variant="elevated">
          <CardContent className="p-4">
            <div className="flex items-start justify-between">
              <div>
                <p className="text-xs text-slate-500 uppercase tracking-wider mb-1">P1 (Tinggi)</p>
                <p className="text-2xl font-bold text-slate-900">{summary?.P1 || 0}</p>
              </div>
              <div className="p-2 rounded-lg bg-orange-100 text-orange-600">
                <AlertCircle className="h-5 w-5" />
              </div>
            </div>
          </CardContent>
        </Card>
        <Card variant="elevated">
          <CardContent className="p-4">
            <div className="flex items-start justify-between">
              <div>
                <p className="text-xs text-slate-500 uppercase tracking-wider mb-1">P2 (Sedang)</p>
                <p className="text-2xl font-bold text-slate-900">{summary?.P2 || 0}</p>
              </div>
              <div className="p-2 rounded-lg bg-amber-100 text-amber-600">
                <CheckCircle className="h-5 w-5" />
              </div>
            </div>
          </CardContent>
        </Card>
        <Card variant="elevated">
          <CardContent className="p-4">
            <div className="flex items-start justify-between">
              <div>
                <p className="text-xs text-slate-500 uppercase tracking-wider mb-1">P3 (Rendah)</p>
                <p className="text-2xl font-bold text-slate-900">{summary?.P3 || 0}</p>
              </div>
              <div className="p-2 rounded-lg bg-slate-100 text-slate-600">
                <XCircle className="h-5 w-5" />
              </div>
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Filters */}
      <Card variant="elevated" padding="lg" className="mb-4">
        <div className="flex flex-col sm:flex-row gap-4">
          <div className="relative flex-1 max-w-md">
            <Filter className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-slate-400" />
            <Input
              placeholder="Cari nama atau ID kasus..."
              value={searchFilter}
              onChange={(e) => { setSearchFilter(e.target.value); setPage(1); }}
              className="pl-10"
            />
          </div>
          <div className="flex flex-wrap gap-3">
            <Select
              value={priorityFilter}
              onChange={(e) => { setPriorityFilter(e.target.value as Priority | 'all'); setPage(1); }}
              options={[
                { value: 'all', label: 'Semua Prioritas' },
                ...PRIORITIES.map(p => ({ value: p, label: `${p} ${getPriorityLabel(p)}` })),
              ]}
              className="w-48"
            />
            <Select
              value={takenFilter}
              onChange={(e) => { setTakenFilter(e.target.value as 'all' | 'belum'); setPage(1); }}
              options={[
                { value: 'all', label: 'Semua Status Diambil' },
                { value: 'belum', label: 'Belum Diambil' },
              ]}
              className="w-44"
            />
            <Select
              value={reasonFilter}
              onChange={(e) => { setReasonFilter(e.target.value as ReasonCode | 'all'); setPage(1); }}
              options={[
                { value: 'all', label: 'Semua Alasan' },
                ...REASON_CODES.map(r => ({ value: r, label: getReasonCodeLabel(r) })),
              ]}
              className="w-48"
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
                    if (filter.startsWith('Prioritas:')) setPriorityFilter('all');
                    else if (filter.startsWith('Alasan:')) setReasonFilter('all');
                    else if (filter === 'Belum diambil') setTakenFilter('all');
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

      {/* Queue Table */}
      <Card variant="elevated">
        <CardContent className="p-0">
          <RecoveryQueueTable
            rows={filteredRows}
            loading={loading}
            onTakeOver={handleTakeOver}
            onViewDetail={(applicant) => {
              setSelectedApplicant(applicant);
              setShowDetail(true);
            }}
            role="cs_kyc_staff"
          />
        </CardContent>
      </Card>

      {filteredRows.length === 0 && !loading && (
        <div className="text-center py-12">
          <Shield className="h-12 w-12 text-slate-300 mx-auto mb-4" />
          <p className="text-slate-500">Tidak ada kasus di antrian recovery</p>
        </div>
      )}

      {/* Detail Modal */}
      <Modal isOpen={showDetail} onClose={() => setShowDetail(false)} size="lg">
        <ModalHeader>
          <ModalTitle>Detail Kasus</ModalTitle>
        </ModalHeader>
        <ModalContent className="space-y-4">
          {selectedApplicant && (
            <div className="space-y-4">
              <div className="flex flex-wrap gap-3">
                <span className={cn('px-2.5 py-0.5 rounded-full text-xs font-medium',
                  selectedApplicant.recovery_state === 'human_review' ? 'bg-orange-100 text-orange-800' : 'bg-slate-100 text-slate-700')}>
                  {getRecoveryStateLabel(selectedApplicant.recovery_state)}
                </span>
                <PriorityBadge priority={selectedApplicant.priority} />
                <RiskBadge level={selectedApplicant.fraud_risk} internal />
              </div>

              <div className="grid grid-cols-2 gap-4 text-sm">
                <div>
                  <p className="text-slate-500 text-xs uppercase tracking-wider">Case Ref</p>
                  <p className="font-medium font-mono">{selectedApplicant.recovery_case_ref || '-'}</p>
                </div>
                <div>
                  <p className="text-slate-500 text-xs uppercase tracking-wider">Pendaftar</p>
                  <p className="font-medium">{selectedApplicant.full_name}</p>
                </div>
                <div>
                  <p className="text-slate-500 text-xs uppercase tracking-wider">Status Pendaftar</p>
                  <p className="font-medium text-slate-900">{selectedApplicant.status}</p>
                </div>
                <div>
                  <p className="text-slate-500 text-xs uppercase tracking-wider">Recovery State</p>
                  <p className="font-medium text-slate-900">{getRecoveryStateLabel(selectedApplicant.recovery_state)}</p>
                </div>
              </div>

              {selectedApplicant.reason_code && (
                <div>
                  <p className="text-slate-500 text-xs uppercase tracking-wider mb-1">Alasan Internal</p>
                  <ReasonTag reasonCode={selectedApplicant.reason_code} />
                </div>
              )}

              {selectedApplicant.recovery_state === 'human_review' && (
                <div className="pt-2">
                  <Button
                    variant="primary"
                    className="w-full"
                    onClick={() => { setShowStaffModal(true); }}
                    leftIcon={<Info className="h-4 w-4" />}
                  >
                    Beri Keputusan Staff
                  </Button>
                </div>
              )}
            </div>
          )}
        </ModalContent>
        <ModalFooter>
          <Button variant="secondary" onClick={() => setShowDetail(false)}>Tutup</Button>
        </ModalFooter>
      </Modal>

      {/* Staff Decision Modal */}
      <StaffDecisionModal
        caseId={selectedApplicant?.recovery_case_ref || '-'}
        isOpen={showStaffModal}
        onClose={() => setShowStaffModal(false)}
        onSubmit={handleStaffDecision}
        allowedDecisions={['approve_recovery', 'request_more_info', 'close_case', 'allow_recovery']}
        requiresNote={true}
        isLoading={deciding}
      />
    </div>
  );
}
