/** Cases List Page */

import { useState, useMemo } from 'react';
import { SimulationBanner, CaseTable } from '@/components/common';
import { Card, CardContent } from '@/components/ui/Card';
import { Button } from '@/components/ui/Button';
import { Input } from '@/components/ui/Input';
import { Select } from '@/components/ui/Select';
import { useApplicants } from '@/hooks/useApi';
import { getRecoveryStateLabel, getPriorityLabel, getRiskLabel } from '@/utils/helpers';
import type { RecoveryState, Priority, FraudRisk } from '@/types/api';
import { Search, Filter, X } from 'lucide-react';

const RECOVERY_STATES: RecoveryState[] = ['detected', 'agent_contacted', 'guided_resubmission', 'awaiting_resubmission', 'revalidation_pending', 'funding_guidance', 'first_transaction_pending', 'human_review', 'resolved', 'opted_out'];
const PRIORITIES: Priority[] = ['P0', 'P1', 'P2', 'P3'];
const RISK_LEVELS: FraudRisk[] = ['low', 'medium', 'high'];

export function Cases() {
  const { data: applicants, loading, error, refetch } = useApplicants();
  const [search, setSearch] = useState('');
  const [stateFilter, setStateFilter] = useState<string>('all');
  const [priorityFilter, setPriorityFilter] = useState<string>('all');
  const [riskFilter, setRiskFilter] = useState<string>('all');

  const filteredApplicants = useMemo(() => {
    if (!applicants) return [];
    return applicants.items
      .filter((a) => {
        if (search && !a.full_name.toLowerCase().includes(search.toLowerCase()) &&
            !a.email.toLowerCase().includes(search.toLowerCase()) &&
            !a.id.toLowerCase().includes(search.toLowerCase())) {
          return false;
        }
        if (stateFilter !== 'all' && a.recovery_state !== stateFilter) return false;
        if (priorityFilter !== 'all' && a.priority !== priorityFilter) return false;
        if (riskFilter !== 'all' && a.fraud_risk !== riskFilter) return false;
        return true;
      })
      .sort((a, b) => {
        // Default sort by created_at descending (newest first)
        return new Date(b.created_at).getTime() - new Date(a.created_at).getTime();
      });
  }, [applicants, search, stateFilter, priorityFilter, riskFilter]);

  const activeFilters: string[] = [
    stateFilter !== 'all' && `Status: ${getRecoveryStateLabel(stateFilter as RecoveryState)}`,
    priorityFilter !== 'all' && `Prioritas: ${getPriorityLabel(priorityFilter as Priority)}`,
    riskFilter !== 'all' && `Risiko: ${getRiskLabel(riskFilter as FraudRisk)}`,
  ].filter(Boolean) as string[];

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
          <p className="text-slate-500 mt-1">{filteredApplicants.length} dari {applicants?.total || 0} pendaftar</p>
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
                ...RECOVERY_STATES.map(s => ({ value: s, label: getRecoveryStateLabel(s) })),
              ]}
              className="w-48"
            />
            <Select
              value={priorityFilter}
              onChange={(e) => setPriorityFilter(e.target.value)}
              options={[
                { value: 'all', label: 'Semua Prioritas' },
                ...PRIORITIES.map(p => ({ value: p, label: getPriorityLabel(p) })),
              ]}
              className="w-40"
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
                  else if (filter.startsWith('Prioritas:')) setPriorityFilter('all');
                  else if (filter.startsWith('Risiko:')) setRiskFilter('all');
                }} className="ml-1 hover:text-brand-900">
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
            rows={filteredApplicants}
            loading={loading}
            onRowClick={(applicant) => {
              window.location.href = `/cases/${applicant.id}`;
            }}
          />
        </CardContent>
      </Card>

      {filteredApplicants.length === 0 && !loading && (
        <div className="text-center py-12">
          <p className="text-slate-500">Tidak ada kasus yang cocok dengan filter</p>
        </div>
      )}
    </div>
  );
}