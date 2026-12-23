/** Dashboard Funnel Page */

import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { FunnelStageCard, SimulationBanner } from '@/components/common';
import { Card, CardHeader, CardTitle, CardContent } from '@/components/ui/Card';
import { Button } from '@/components/ui/Button';
import { Select } from '@/components/ui/Select';
import { useFunnelMetrics, useRecoveryQueueSummary, useRecoveryStatusSummary, useDemoReset } from '@/hooks/useApi';
import { formatNumber, formatPercentage, cn } from '@/utils/helpers';
import type { FunnelStage } from '@/types/api';
import { ArrowRight, AlertCircle, CheckCircle, DollarSign, TrendingUp, RefreshCw } from 'lucide-react';

export function Dashboard() {
  const navigate = useNavigate();
  const { data: funnelData, loading: funnelLoading, error: funnelError, refetch: refetchFunnel } = useFunnelMetrics();
  const { data: queueData } = useRecoveryQueueSummary();
  const { data: statusData } = useRecoveryStatusSummary();
  const { execute: resetDemo, loading: resettingDemo } = useDemoReset();
  const [dateRange, setDateRange] = useState('01 Jan—31 Jan');

  const handleResetDemo = async () => {
    if (!window.confirm('Yakin ingin mengembalikan semua data demo ke kondisi seed awal? Data yang telah diubah selama demo akan hilang.')) {
      return;
    }
    try {
      await resetDemo();
      window.location.reload();
    } catch {
      // Error sudah ditangani oleh hook (disimpan ke state resetError)
    }
  };

  const dateRangeOptions = [
    { value: '01 Jan—31 Jan', label: '01 Jan — 31 Jan' },
    { value: '01 Feb—28 Feb', label: '01 Feb — 28 Feb' },
    { value: '01 Mar—31 Mar', label: '01 Mar — 31 Mar' },
  ];

  if (funnelError) {
    return (
      <div className="space-y-4">
        <SimulationBanner />
        <div className="text-center py-12">
          <AlertCircle className="h-12 w-12 text-red-400 mx-auto mb-4" />
          <h3 className="text-lg font-medium text-slate-900">Gagal memuat data funnel</h3>
          <p className="text-slate-500 mt-1">{funnelError.message}</p>
          <Button variant="primary" onClick={refetchFunnel} className="mt-4">
            Coba Lagi
          </Button>
        </div>
      </div>
    );
  }

  // Transform funnel data for cards
  const funnelStages: FunnelStage[] = funnelData?.stages || [
    { name: 'Install', count: 100, value_state: 'available', denominator: null, rate: null },
    { name: 'Homepage', count: 42, value_state: 'available', denominator: 100, rate: 42 },
    { name: 'Mulai KYC', count: 9, value_state: 'available', denominator: 42, rate: 21.43 },
    { name: 'Selesai KYC', count: 7, value_state: 'available', denominator: 9, rate: 77.78 },
    { name: 'Disetujui', count: 5, value_state: 'available', denominator: 7, rate: 71.43 },
    { name: 'Transaksi Pertama', count: 3, value_state: 'available', denominator: 5, rate: 60 },
  ];

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Dashboard Funnel</h1>
          <p className="text-slate-500 mt-1">Monitoring aliran pendaftar dari install sampai transaksi pertama</p>
        </div>
        <div className="flex items-center gap-3">
          <Select
            value={dateRange}
            onChange={(e) => setDateRange(e.target.value)}
            options={dateRangeOptions}
            className="w-56"
          />
          <Button variant="secondary" onClick={refetchFunnel} disabled={funnelLoading} leftIcon={<TrendingUp className="h-4 w-4" />}>
            Refresh
          </Button>
          <Button
            variant="outline"
            onClick={handleResetDemo}
            disabled={resettingDemo}
            leftIcon={<RefreshCw className="h-4 w-4" />}
          >
            {resettingDemo ? 'Mengreset…' : 'Reset Data Demo'}
          </Button>
        </div>
      </div>

      <SimulationBanner />

      {/* Funnel Overview */}
      <Card variant="elevated" padding="lg">
        <CardHeader>
          <CardTitle>Funnel Overview</CardTitle>
        </CardHeader>
        <CardContent>
          <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-5 gap-3">
            {funnelStages.map((stage) => (
              <FunnelStageCard
                key={stage.name}
                name={stage.name}
                count={stage.count ?? 0}
                valueState={stage.value_state}
                denominator={stage.denominator ?? null}
                rate={stage.rate ?? null}
                isSimulation={funnelData?.is_simulation ?? true}
                onClick={() => navigate('/cases')}
              />
            ))}
          </div>
        </CardContent>
      </Card>

      {/* Key Metrics */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <MetricCard
          title="KYC Completion"
          value={funnelData?.kyc_completion_rate !== undefined ? formatPercentage(funnelData.kyc_completion_rate) : '77.78%'}
          subtitle="7 / 9 = 77,78%"
          label="deskriptif simulasi"
          icon={<CheckCircle className="h-5 w-5" />}
          iconColor="text-emerald-600 bg-emerald-100"
        />
        <MetricCard
          title="Recovery Ditolak"
          value={funnelData?.recovery_rate !== undefined ? formatPercentage(funnelData.recovery_rate) : '50%'}
          subtitle="1 / 2 = 50%"
          label="seed simulasi"
          icon={<AlertCircle className="h-5 w-5" />}
          iconColor="text-amber-600 bg-amber-100"
        />
        <MetricCard
          title="First Transaction"
          value={funnelData?.first_transaction_rate !== undefined ? formatPercentage(funnelData.first_transaction_rate) : '60%'}
          subtitle="3 / 5 = 60%"
          label="deskriptif simulasi"
          icon={<TrendingUp className="h-5 w-5" />}
          iconColor="text-brand-600 bg-brand-100"
        />
        <MetricCard
          title="CAC per User"
          value={funnelData?.cac_per_user !== undefined ? `Rp${formatNumber(funnelData.cac_per_user)}` : 'Rp166.667'}
          subtitle="Brief simulasi"
          label="brief/simulasi"
          icon={<DollarSign className="h-5 w-5" />}
          iconColor="text-violet-600 bg-violet-100"
        />
      </div>

      {/* Recovery Status & Queue */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Recovery Status */}
        <Card variant="elevated">
          <CardHeader>
            <CardTitle>Status Recovery</CardTitle>
          </CardHeader>
          <CardContent className="space-y-3">
            {statusData ? (
              <>
                <div className="flex items-center justify-between py-2 border-b border-slate-100">
                  <span className="text-sm text-slate-700">KTP buram</span>
                  <span className="font-mono font-medium text-slate-900">{statusData.ktp_blurry || 0}</span>
                </div>
                <div className="flex items-center justify-between py-2 border-b border-slate-100">
                  <span className="text-sm text-slate-700">NPWP tidak cocok</span>
                  <span className="font-mono font-medium text-slate-900">{statusData.npwp_mismatch || 0}</span>
                </div>
                <div className="flex items-center justify-between py-2 border-b border-slate-100">
                  <span className="text-sm text-slate-700">Disetujui belum funding</span>
                  <span className="font-mono font-medium text-slate-900">{statusData.approved_no_funding || 0}</span>
                </div>
                <div className="flex items-center justify-between py-2">
                  <span className="text-sm text-slate-700">Review staf</span>
                  <span className="font-mono font-medium text-slate-900">{statusData.human_review || 0}</span>
                </div>
                <div className="flex items-center justify-between py-2 border-t border-slate-100">
                  <span className="text-sm font-medium text-slate-900">Total</span>
                  <span className="font-mono font-medium text-slate-900">{statusData.total_cases || 0}</span>
                </div>
              </>
            ) : (
              <div className="space-y-3">
                <div className="flex items-center justify-between py-2 border-b border-slate-100">
                  <span className="text-sm text-slate-700">KTP buram</span>
                  <span className="font-mono font-medium text-slate-900">1</span>
                </div>
                <div className="flex items-center justify-between py-2 border-b border-slate-100">
                  <span className="text-sm text-slate-700">NPWP tidak cocok</span>
                  <span className="font-mono font-medium text-slate-900">1</span>
                </div>
                <div className="flex items-center justify-between py-2">
                  <span className="text-sm text-slate-700">Disetujui belum funding</span>
                  <span className="font-mono font-medium text-slate-900">2</span>
                </div>
              </div>
            )}
          </CardContent>
        </Card>

        {/* Recovery Queue */}
        <Card variant="elevated">
          <CardHeader className="flex flex-row items-center justify-between">
            <CardTitle>Recovery Queue</CardTitle>
          </CardHeader>
          <CardContent className="space-y-3">
            {queueData ? (
              <>
                <div className="flex gap-2 flex-wrap">
                  <QueuePriorityBadge priority="P0" count={queueData.P0 || 0} />
                  <QueuePriorityBadge priority="P1" count={queueData.P1 || 0} />
                  <QueuePriorityBadge priority="P2" count={queueData.P2 || 0} />
                  <QueuePriorityBadge priority="P3" count={queueData.P3 || 0} />
                </div>
                <div className="flex gap-2 flex-wrap mt-2">
                  <span className="text-xs text-slate-500">Total: {queueData.total}</span>
                </div>
              </>
            ) : (
              <>
                <div className="flex gap-2 flex-wrap">
                  <QueuePriorityBadge priority="P0" count={0} />
                  <QueuePriorityBadge priority="P1" count={2} />
                  <QueuePriorityBadge priority="P2" count={1} />
                  <QueuePriorityBadge priority="P3" count={2} />
                </div>
                <div className="flex gap-2 flex-wrap mt-2">
                  <span className="text-xs text-slate-500">Total: 5</span>
                </div>
              </>
            )}
            <Button variant="outline" className="w-full mt-2" leftIcon={<ArrowRight className="h-4 w-4" />}>
              Buka Recovery Queue
            </Button>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}

interface MetricCardProps {
  title: string;
  value: string;
  subtitle: string;
  label: string;
  icon: React.ReactNode;
  iconColor: string;
}

function MetricCard({ title, value, subtitle, label, icon, iconColor }: MetricCardProps) {
  return (
    <Card variant="elevated">
      <CardContent className="p-4">
        <div className="flex items-start justify-between">
          <div>
            <p className="text-xs text-slate-500 uppercase tracking-wider mb-1">{title}</p>
            <p className="text-2xl font-bold text-slate-900">{value}</p>
            <p className="text-xs text-slate-500 mt-1">{subtitle}</p>
            <span className="inline-block mt-2 px-2 py-0.5 rounded text-xs font-medium bg-slate-100 text-slate-600">{label}</span>
          </div>
          <div className={cn('p-2 rounded-lg', iconColor)}>
            {icon}
          </div>
        </div>
      </CardContent>
    </Card>
  );
}

interface QueuePriorityBadgeProps {
  priority: 'P0' | 'P1' | 'P2' | 'P3';
  count: number;
}

function QueuePriorityBadge({ priority, count }: QueuePriorityBadgeProps) {
  const colors = {
    P0: 'bg-red-100 text-red-700 border-red-200',
    P1: 'bg-orange-100 text-orange-700 border-orange-200',
    P2: 'bg-amber-100 text-amber-700 border-amber-200',
    P3: 'bg-blue-100 text-blue-700 border-blue-200',
  };
  return (
    <span className={cn('inline-flex items-center px-2.5 py-1 rounded-full text-xs font-medium border', colors[priority])}>
      {priority} <span className="ml-1 font-bold">{count}</span>
    </span>
  );
}