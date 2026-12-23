/** Recovery Queue Page */

import { useState, useMemo } from 'react';
import { SimulationBanner, CaseTable, RecoveryStatusBadge, PriorityBadge, RiskBadge, ReasonTag } from '@/components/common';
import { Card, CardContent } from '@/components/ui/Card';
import { Button } from '@/components/ui/Button';
import { Input } from '@/components/ui/Input';
import { Select } from '@/components/ui/Select';
import { Modal, ModalHeader, ModalTitle, ModalContent, ModalFooter } from '@/components/ui/Modal';
import { Tabs, TabsList, TabsTrigger } from '@/components/ui/Tabs';
import { useRecoveryQueue, useRecoveryCases, useRecoveryQueueSummary, useSimulatorWebhook } from '@/hooks/useApi';
import { cn, getRecoveryStateLabel, getRiskLabel } from '@/utils/helpers';
import type { RecoveryCase } from '@/types/api';
import { Filter, X, Shield, AlertCircle, CheckCircle, RefreshCw } from 'lucide-react';
const RISK_LEVELS = ['low', 'medium', 'high'] as const;
const STATES = ['detected', 'agent_contacted', 'guided_resubmission', 'awaiting_resubmission', 'revalidation_pending', 'funding_guidance', 'first_transaction_pending', 'human_review', 'resolved', 'opted_out'] as const;

export function RecoveryQueue() {
  const { data: queue, loading: queueLoading, error: queueError, refetch: refetchQueue } = useRecoveryQueue();
  const { data: cases } = useRecoveryCases();
  const { data: summary } = useRecoveryQueueSummary();
  const { execute: sendWebhook } = useSimulatorWebhook();

  const [activeTab, setActiveTab] = useState<'all' | 'P0' | 'P1' | 'P2' | 'P3'>('all');
  const handleTabChange = (value: string) => setActiveTab(value as 'all' | 'P0' | 'P1' | 'P2' | 'P3');
  const [search, setSearch] = useState('');
  const [stateFilter, setStateFilter] = useState<string>('all');
  const [riskFilter, setRiskFilter] = useState<string>('all');

  const [selectedCase, setSelectedCase] = useState<RecoveryCase | null>(null);
  const [showDetail, setShowDetail] = useState(false);
  const [showStaffModal, setShowStaffModal] = useState(false);
  const [staffDecision, setStaffDecision] = useState<'approve_recovery' | 'request_more_info' | 'close_case' | 'allow_recovery'>('approve_recovery');
  const [staffNotes, setStaffNotes] = useState('');

  const filteredQueue = useMemo(() => {
    if (!queue) return [];
    return queue
      .filter((item) => {
        if (activeTab !== 'all' && item.priority !== activeTab) return false;
        if (search && !item.applicant_name.toLowerCase().includes(search.toLowerCase()) &&
            !item.applicant_email.toLowerCase().includes(search.toLowerCase()) &&
            !item.case_id.toLowerCase().includes(search.toLowerCase())) {
          return false;
        }
        if (stateFilter !== 'all' && item.recovery_state !== stateFilter) return false;
        if (riskFilter !== 'all' && item.fraud_risk !== riskFilter) return false;
        return true;
      })
      .sort((a, b) => {
        // Default sort by priority (P0 first)
        const priorityOrder = { P0: 0, P1: 1, P2: 2, P3: 3 };
        const aPriority = priorityOrder[a.priority as keyof typeof priorityOrder] ?? 99;
        const bPriority = priorityOrder[b.priority as keyof typeof priorityOrder] ?? 99;
        if (aPriority !== bPriority) return aPriority - bPriority;
        // Then by recovery score descending
        return (b.recovery_score ?? 0) - (a.recovery_score ?? 0);
      });
  }, [queue, activeTab, search, stateFilter, riskFilter]);

  const handleStaffDecision = async () => {
    if (!selectedCase) return;
    const conversationId = selectedCase.whatsapp_conversation?.id || crypto.randomUUID();
    await sendWebhook({
      event_id: `evt_${Date.now()}_${Math.random().toString(36).slice(2, 11)}`,
      idempotency_key: `idem_${Date.now()}_${Math.random().toString(36).slice(2, 11)}`,
      channel: 'whatsapp_simulator',
      event_type: 'button_clicked',
      conversation_id: conversationId,
      applicant_id: selectedCase.applicant_id,
      payload: { action_key: staffDecision },
      occurred_at: new Date().toISOString(),
    });
    setShowStaffModal(false);
    setStaffNotes('');
    refetchQueue();
  };

  const activeFilters: string[] = [
    stateFilter !== 'all' && `Status: ${getRecoveryStateLabel(stateFilter as any)}`,
    riskFilter !== 'all' && `Risiko: ${getRiskLabel(riskFilter as any)}`,
  ].filter(Boolean) as string[];

  if (queueError) {
    return (
      <div className="space-y-4">
        <SimulationBanner />
        <div className="text-center py-12">
          <AlertCircle className="h-12 w-12 text-red-400 mx-auto mb-4" />
          <h3 className="text-lg font-medium text-slate-900">Gagal memuat antrian</h3>
          <p className="text-slate-500 mt-1">{queueError.message}</p>
          <Button variant="primary" onClick={refetchQueue} className="mt-4">Coba Lagi</Button>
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
          <p className="text-slate-500 mt-1">Antrian kasus recovery yang butuh ditangani</p>
        </div>
        <Button variant="secondary" onClick={refetchQueue} disabled={queueLoading} leftIcon={<RefreshCw className="h-4 w-4" />}>
          Refresh
        </Button>
      </div>

      <SimulationBanner />

      {/* Summary Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-4">
        <SummaryStat title="Total Antrian" value={summary?.total || queue?.length || 0} icon={<Shield className="h-5 w-5" />} color="bg-brand-100 text-brand-600" />
        <SummaryStat title="P0 (Kritis)" value={summary?.P0 || 0} icon={<AlertCircle className="h-5 w-5" />} color="bg-red-100 text-red-600" />
        <SummaryStat title="P1 (Tinggi)" value={summary?.P1 || 0} icon={<AlertCircle className="h-5 w-5" />} color="bg-orange-100 text-orange-600" />
        <SummaryStat title="P2 (Sedang)" value={summary?.P2 || 0} icon={<AlertCircle className="h-5 w-5" />} color="bg-amber-100 text-amber-600" />
        <SummaryStat title="P3 (Rendah)" value={summary?.P3 || 0} icon={<CheckCircle className="h-5 w-5" />} color="bg-blue-100 text-blue-600" />
      </div>

      {/* Priority Tabs */}
      <Tabs value={activeTab} onValueChange={handleTabChange} className="mb-4">
        <TabsList className="grid w-full grid-cols-5">
          <TabsTrigger value="all">Semua</TabsTrigger>
          <TabsTrigger value="P0">P0 Kritis</TabsTrigger>
          <TabsTrigger value="P1">P1 Tinggi</TabsTrigger>
          <TabsTrigger value="P2">P2 Sedang</TabsTrigger>
          <TabsTrigger value="P3">P3 Rendah</TabsTrigger>
        </TabsList>
      </Tabs>

      {/* Filters */}
      <Card variant="elevated" padding="lg" className="mb-4">
        <div className="flex flex-col sm:flex-row gap-4">
          <div className="relative flex-1 max-w-md">
            <Filter className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-slate-400" />
            <Input
              placeholder="Cari nama, email, atau ID kasus..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              className="pl-10"
            />
          </div>
          <div className="flex flex-wrap gap-3">
            <Select
              value={stateFilter}
              onChange={(e) => setStateFilter(e.target.value)}
              options={[
                { value: 'all', label: 'Semua Status' },
                ...STATES.map(s => ({ value: s, label: getRecoveryStateLabel(s) })),
              ]}
              className="w-48"
            />
            <Select
              value={riskFilter}
              onChange={(e) => setRiskFilter(e.target.value)}
              options={[
                { value: 'all', label: 'Semua Risiko' },
                ...RISK_LEVELS.map(r => ({ value: r, label: getRiskLabel(r) })),
              ]}
              className="w-40"
            />
          </div>
        </div>

        {activeFilters.length > 0 && (
          <div className="mt-4 flex flex-wrap gap-2">
            {activeFilters.map((filter, i) => (
              <span key={i} className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-xs font-medium bg-brand-100 text-brand-700 border border-brand-200">
                {filter}
                <button onClick={() => {
                  if (filter.startsWith('Status:')) setStateFilter('all');
                  else if (filter.startsWith('Risiko:')) setRiskFilter('all');
                }} className="ml-1 hover:text-brand-900">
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
          <CaseTable
            rows={filteredQueue.map(q => ({
              id: q.case_id,
              external_ref: q.case_id,
              full_name: q.applicant_name,
              email: q.applicant_email,
              phone: '',
              status: 'kyc_rejected' as any,
              recovery_case_id: q.case_id,
              recovery_case_ref: q.case_id,
              recovery_state: q.recovery_state,
              reason_code: q.reason_codes[0] || null,
              fraud_risk: q.fraud_risk,
              priority: q.priority,
              created_at: q.created_at,
              updated_at: q.created_at,
            }))}
            loading={queueLoading}
            onRowClick={(applicant) => {
              const fullCase = cases?.find(c => c.id === applicant.id);
              if (fullCase) {
                setSelectedCase(fullCase);
                setShowDetail(true);
              }
            }}
          />
        </CardContent>
      </Card>

      {filteredQueue.length === 0 && !queueLoading && (
        <div className="text-center py-12">
          <Shield className="h-12 w-12 text-slate-300 mx-auto mb-4" />
          <p className="text-slate-500">Tidak ada kasus di antrian</p>
        </div>
      )}

      {/* Detail Modal */}
      <Modal isOpen={showDetail} onClose={() => setShowDetail(false)} size="lg">
        <ModalHeader>
          <ModalTitle>Detail Kasus</ModalTitle>
        </ModalHeader>
        <ModalContent className="space-y-4">
          {selectedCase && (
            <div className="space-y-4">
              <div className="flex flex-wrap gap-3">
                <RecoveryStatusBadge state={selectedCase.state} />
                <PriorityBadge priority={selectedCase.priority} />
                <RiskBadge level={selectedCase.fraud_risk} />
              </div>

              <div className="grid grid-cols-2 gap-4 text-sm">
                <div>
                  <p className="text-slate-500">Next Action</p>
                  <p className="font-medium">{selectedCase.next_action?.replace(/_/g, ' ') || '-'}</p>
                </div>
                <div>
                  <p className="text-slate-500">Recovery Score</p>
                  <p className="font-medium">{selectedCase.recovery_score || 0}%</p>
                </div>
              </div>

              {selectedCase.reason_codes && selectedCase.reason_codes.length > 0 && (
                <div>
                  <p className="text-slate-500 text-sm mb-2">Alasan Penolakan</p>
                  <div className="flex flex-wrap gap-2">
                    {selectedCase.reason_codes.map((code, i) => (
                      <ReasonTag key={i} reasonCode={code} />
                    ))}
                  </div>
                </div>
              )}

              {selectedCase.state === 'human_review' && (
                <Button
                  variant="primary"
                  className="w-full"
                  onClick={() => { setStaffDecision('approve_recovery'); setShowStaffModal(true); }}
                  leftIcon={<CheckCircle className="h-4 w-4" />}
                >
                  Beri Keputusan Staff
                </Button>
              )}
            </div>
          )}
        </ModalContent>
        <ModalFooter>
          <Button variant="secondary" onClick={() => setShowDetail(false)}>Tutup</Button>
        </ModalFooter>
      </Modal>

      {/* Staff Decision Modal */}
      <Modal isOpen={showStaffModal} onClose={() => setShowStaffModal(false)} size="md">
        <ModalHeader>
          <ModalTitle>Keputusan Staff</ModalTitle>
        </ModalHeader>
        <ModalContent className="space-y-4">
          <div>
            <label className="block text-sm font-medium text-slate-700 mb-1">Keputusan</label>
            <Select
              value={staffDecision}
              onChange={(e) => setStaffDecision(e.target.value as 'approve_recovery' | 'request_more_info' | 'close_case' | 'allow_recovery')}
              options={[
                { value: 'approve_recovery', label: 'Setujui Recovery' },
                { value: 'allow_recovery', label: 'Izinkan Recovery' },
                { value: 'request_more_info', label: 'Minta Info Tambahan' },
                { value: 'close_case', label: 'Tutup Kasus' },
              ]}
              className="w-full"
            />
          </div>
          <div>
            <label className="block text-sm font-medium text-slate-700 mb-1">Catatan</label>
            <textarea
              value={staffNotes}
              onChange={(e) => setStaffNotes(e.target.value)}
              placeholder="Alasan keputusan..."
              className="w-full p-3 border border-slate-300 rounded-lg focus:ring-2 focus:ring-brand-500 focus:border-brand-500"
              rows={3}
            />
          </div>
        </ModalContent>
        <ModalFooter>
          <Button variant="secondary" onClick={() => setShowStaffModal(false)}>Batal</Button>
          <Button variant={staffDecision === 'approve_recovery' || staffDecision === 'allow_recovery' ? 'primary' : 'danger'} onClick={handleStaffDecision}>
            {staffDecision === 'approve_recovery' || staffDecision === 'allow_recovery' ? 'Setujui' : 'Tolak'}
          </Button>
        </ModalFooter>
      </Modal>
    </div>
  );
}

interface SummaryStatProps {
  title: string;
  value: number;
  icon: React.ReactNode;
  color: string;
}

function SummaryStat({ title, value, icon, color }: SummaryStatProps) {
  return (
    <Card variant="elevated">
      <CardContent className="p-4">
        <div className="flex items-start justify-between">
          <div>
            <p className="text-xs text-slate-500 uppercase tracking-wider mb-1">{title}</p>
            <p className="text-2xl font-bold text-slate-900">{value}</p>
          </div>
          <div className={cn('p-2 rounded-lg', color)}>
            {icon}
          </div>
        </div>
      </CardContent>
    </Card>
  );
}