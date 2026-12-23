/** Impact Report Page */

import { useState } from 'react';
import { SimulationBanner, BeforeAfterFunnel, FunnelChart, EmptyErrorState } from '@/components/common';
import { Card, CardHeader, CardTitle, CardContent } from '@/components/ui/Card';
import { Button } from '@/components/ui/Button';
import { Select } from '@/components/ui/Select';
import { Tabs, TabsList, TabsTrigger, TabsContent } from '@/components/ui/Tabs';
import { useFunnelMetrics, useFunnelComparison, useImpactReport } from '@/hooks/useApi';
import { cn, formatCurrency } from '@/utils/helpers';
import type { FunnelStage } from '@/types/api';
import { ArrowRight, TrendingUp, CheckCircle, Target, DollarSign, BarChart3, Shield, Clock, AlertCircle, TrendingDown, Users } from 'lucide-react';

const DATE_RANGES = [
  { value: '01 Jan—31 Jan', label: '01 Jan — 31 Jan' },
  { value: '01 Feb—28 Feb', label: '01 Feb — 28 Feb' },
  { value: '01 Mar—31 Mar', label: '01 Mar — 31 Mar' },
  { value: 'custom', label: 'Custom Range' },
];

export function ImpactReport() {
  const { data: funnelData, loading: funnelLoading, error: funnelError, refetch: refetchFunnel } = useFunnelMetrics();
  const { data: comparisonData } = useFunnelComparison({ beforeDate: '2026-01-01', afterDate: '2026-01-31' });
  const { data: impactData } = useImpactReport();

  const [dateRange, setDateRange] = useState('01 Jan—31 Jan');
  const handleDateRangeChange = (value: string) => setDateRange(value);
  const [activeTab, setActiveTab] = useState<'summary' | 'funnel' | 'recovery' | 'roi'>('summary');
  const handleTabChange = (value: string) => setActiveTab(value as 'summary' | 'funnel' | 'recovery' | 'roi');

  const funnelStages: FunnelStage[] = funnelData?.stages || [
    { name: 'Install', count: 100, value_state: 'available', denominator: null, rate: null },
    { name: 'Homepage', count: 42, value_state: 'available', denominator: 100, rate: 42 },
    { name: 'Mulai KYC', count: 9, value_state: 'available', denominator: 42, rate: 21.43 },
    { name: 'Selesai KYC', count: 7, value_state: 'available', denominator: 9, rate: 77.78 },
    { name: 'Disetujui', count: 5, value_state: 'available', denominator: 7, rate: 71.43 },
    { name: 'Transaksi Pertama', count: 3, value_state: 'available', denominator: 5, rate: 60 },
  ];

  if (funnelError) {
    return (
      <div className="space-y-4">
        <SimulationBanner />
        <EmptyErrorState
          type="error"
          title="Gagal memuat data"
          actionLabel="Coba Lagi"
          onAction={refetchFunnel}
        />
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Laporan Dampak Recovery</h1>
          <p className="text-slate-500 mt-1">Analisis performa recovery agent dan perbandingan funnel</p>
        </div>
        <div className="flex items-center gap-3">
          <Select
            value={dateRange}
            onChange={(e) => handleDateRangeChange(e.target.value)}
            options={DATE_RANGES}
            className="w-56"
          />
          <Button variant="secondary" onClick={refetchFunnel} disabled={funnelLoading} leftIcon={<TrendingUp className="h-4 w-4" />}>
            Refresh
          </Button>
        </div>
      </div>

      <SimulationBanner />

      {/* Tabs */}
      <Tabs value={activeTab} onValueChange={handleTabChange}>
        <TabsList className="grid w-full grid-cols-4">
          <TabsTrigger value="summary">Ringkasan</TabsTrigger>
          <TabsTrigger value="funnel">Perbandingan Funnel</TabsTrigger>
          <TabsTrigger value="recovery">Performa Recovery</TabsTrigger>
          <TabsTrigger value="roi">ROI & CAC</TabsTrigger>
        </TabsList>

        {/* Summary Tab */}
        <TabsContent value="summary" className="space-y-6">
          {/* Key Metrics */}
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
            <Card variant="elevated">
              <CardContent className="p-4">
                <div className="flex items-start justify-between">
                  <div>
                    <p className="text-xs text-slate-500 uppercase tracking-wider mb-1">Total Recovery</p>
                    <p className="text-2xl font-bold text-slate-900">{impactData?.total_recovered || 156}</p>
                    <p className="text-xs text-slate-500 mt-1">Kasus berhasil dipulihkan</p>
                  </div>
                  <div className="p-2 rounded-lg bg-emerald-100 text-emerald-600">
                    <CheckCircle className="h-6 w-6" />
                  </div>
                </div>
                <div className="mt-3 inline-flex items-center gap-1 px-2 py-1 rounded-full text-xs font-medium bg-emerald-100 text-emerald-700">
                  <TrendingUp className="h-3 w-3" />
                  +12.5% vs bulan lalu
                </div>
              </CardContent>
            </Card>
            <Card variant="elevated">
              <CardContent className="p-4">
                <div className="flex items-start justify-between">
                  <div>
                    <p className="text-xs text-slate-500 uppercase tracking-wider mb-1">Recovery Rate</p>
                    <p className="text-2xl font-bold text-slate-900">{(impactData?.recovery_rate || 34.5).toFixed(1)}%</p>
                    <p className="text-xs text-slate-500 mt-1">Dari total kasus ditolak</p>
                  </div>
                  <div className="p-2 rounded-lg bg-brand-100 text-brand-600">
                    <TrendingUp className="h-6 w-6" />
                  </div>
                </div>
                <div className="mt-3 inline-flex items-center gap-1 px-2 py-1 rounded-full text-xs font-medium bg-emerald-100 text-emerald-700">
                  <TrendingUp className="h-3 w-3" />
                  +3.2% vs bulan lalu
                </div>
              </CardContent>
            </Card>
            <Card variant="elevated">
              <CardContent className="p-4">
                <div className="flex items-start justify-between">
                  <div>
                    <p className="text-xs text-slate-500 uppercase tracking-wider mb-1">First Transaction</p>
                    <p className="text-2xl font-bold text-slate-900">{impactData?.first_transactions || 89}</p>
                    <p className="text-xs text-slate-500 mt-1">Pendaftar transaksi pertama</p>
                  </div>
                  <div className="p-2 rounded-lg bg-violet-100 text-violet-600">
                    <Target className="h-6 w-6" />
                  </div>
                </div>
                <div className="mt-3 inline-flex items-center gap-1 px-2 py-1 rounded-full text-xs font-medium bg-emerald-100 text-emerald-700">
                  <TrendingUp className="h-3 w-3" />
                  +8.7% vs bulan lalu
                </div>
              </CardContent>
            </Card>
            <Card variant="elevated">
              <CardContent className="p-4">
                <div className="flex items-start justify-between">
                  <div>
                    <p className="text-xs text-slate-500 uppercase tracking-wider mb-1">Est. Revenue Recovery</p>
                    <p className="text-2xl font-bold text-slate-900">{formatCurrency(impactData?.estimated_revenue_recovery || 1250000000)}</p>
                    <p className="text-xs text-slate-500 mt-1">Potensial pendapatan dipulihkan</p>
                  </div>
                  <div className="p-2 rounded-lg bg-amber-100 text-amber-600">
                    <DollarSign className="h-6 w-6" />
                  </div>
                </div>
                <div className="mt-3 inline-flex items-center gap-1 px-2 py-1 rounded-full text-xs font-medium bg-emerald-100 text-emerald-700">
                  <TrendingUp className="h-3 w-3" />
                  +15.3% vs bulan lalu
                </div>
              </CardContent>
            </Card>
          </div>

          {/* Quick Stats */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <Card variant="elevated">
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <BarChart3 className="h-5 w-5" />
                  Funnel Overview
                </CardTitle>
              </CardHeader>
              <CardContent>
                <FunnelChart stages={funnelStages} showRates={true} />
              </CardContent>
            </Card>

            <Card variant="elevated">
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <Target className="h-5 w-5" />
                  Recovery Performance by Reason
                </CardTitle>
              </CardHeader>
              <CardContent className="space-y-3">
                {impactData?.by_reason?.map((item, i) => (
                  <RecoveryReasonRow key={i} {...item} />
                )) || (
                  <>
                    <RecoveryReasonRow reason="KTP buram" total={8} recovered={5} rate={62.5} />
                    <RecoveryReasonRow reason="NPWP tidak cocok" total={5} recovered={2} rate={40} />
                    <RecoveryReasonRow reason="Disetujui belum funding" total={12} recovered={9} rate={75} />
                    <RecoveryReasonRow reason="KYC expired" total={6} recovered={3} rate={50} />
                  </>
                )}
              </CardContent>
            </Card>
          </div>

          {/* Comparison Summary */}
          {comparisonData && (
            <Card variant="elevated">
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <TrendingUp className="h-5 w-5" />
                  Perbandingan Sebelum/Sesudah Recovery Agent
                </CardTitle>
              </CardHeader>
              <CardContent>
                <div className="grid grid-cols-1 sm:grid-cols-3 gap-6">
                  <ComparisonMetric
                    label="KYC Completion"
                    before={comparisonData.before.kyc_completion_rate}
                    after={comparisonData.after.kyc_completion_rate}
                  />
                  <ComparisonMetric
                    label="Recovery Rate"
                    before={comparisonData.before.recovery_rate}
                    after={comparisonData.after.recovery_rate}
                  />
                  <ComparisonMetric
                    label="First Transaction"
                    before={comparisonData.before.first_transaction_rate}
                    after={comparisonData.after.first_transaction_rate}
                  />
                </div>
              </CardContent>
            </Card>
          )}
        </TabsContent>

        {/* Funnel Comparison Tab */}
        <TabsContent value="funnel" className="space-y-6">
          {comparisonData && (
            <>
              <BeforeAfterFunnel
                beforeStages={comparisonData.before.funnel_stages || []}
                afterStages={comparisonData.after.funnel_stages || []}
                afterAvailable={true}
              />

              <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                <Card variant="elevated">
                  <CardHeader>
                    <CardTitle>Sebelum Recovery Agent</CardTitle>
                  </CardHeader>
                  <CardContent>
                    <FunnelChart
                      stages={comparisonData.before.funnel_stages || funnelStages}
                      showRates={true}
                    />
                  </CardContent>
                </Card>

                <Card variant="elevated">
                  <CardHeader>
                    <CardTitle>Sesudah Recovery Agent</CardTitle>
                  </CardHeader>
                  <CardContent>
                    <FunnelChart
                      stages={comparisonData.after.funnel_stages || funnelStages}
                      showRates={true}
                    />
                  </CardContent>
                </Card>
              </div>
            </>
          )}
        </TabsContent>

        {/* Recovery Performance Tab */}
        <TabsContent value="recovery" className="space-y-6">
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <Card variant="elevated">
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <CheckCircle className="h-5 w-5" />
                  Recovery Rate by Priority
                </CardTitle>
              </CardHeader>
              <CardContent className="space-y-4">
                {impactData?.by_priority?.map((item, i) => (
                  <PriorityRecoveryRow key={i} {...item} />
                )) || (
                  <>
                    <PriorityRecoveryRow priority="P0" total={12} recovered={8} avg_time={2.5} />
                    <PriorityRecoveryRow priority="P1" total={25} recovered={15} avg_time={4.2} />
                    <PriorityRecoveryRow priority="P2" total={40} recovered={22} avg_time={6.8} />
                    <PriorityRecoveryRow priority="P3" total={30} recovered={18} avg_time={9.1} />
                  </>
                )}
              </CardContent>
            </Card>

            <Card variant="elevated">
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <Shield className="h-5 w-5" />
                  Recovery Rate by Fraud Risk
                </CardTitle>
              </CardHeader>
              <CardContent className="space-y-4">
                {impactData?.by_fraud_risk?.map((item, i) => (
                  <RiskRecoveryRow key={i} {...item} />
                )) || (
                  <>
                    <RiskRecoveryRow risk="low" total={50} recovered={35} />
                    <RiskRecoveryRow risk="medium" total={35} recovered={18} />
                    <RiskRecoveryRow risk="high" total={22} recovered={5} />
                  </>
                )}
              </CardContent>
            </Card>
          </div>

          <Card variant="elevated">
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Clock className="h-5 w-5" />
                Waktu Rata-rata Recovery
              </CardTitle>
            </CardHeader>
            <CardContent>
              <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
                <TimeMetric label="P0 (Kritis)" value="2.5 hari" icon={<Target className="h-5 w-5" />} color="bg-red-100 text-red-600" />
                <TimeMetric label="P1 (Tinggi)" value="4.2 hari" icon={<AlertCircle className="h-5 w-5" />} color="bg-orange-100 text-orange-600" />
                <TimeMetric label="P2-P3" value="7.5 hari" icon={<TrendingDown className="h-5 w-5" />} color="bg-blue-100 text-blue-600" />
              </div>
            </CardContent>
          </Card>
        </TabsContent>

        {/* ROI Tab */}
        <TabsContent value="roi" className="space-y-6">
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
            <Card variant="elevated">
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <DollarSign className="h-5 w-5" />
                  Cost per Recovery
                </CardTitle>
              </CardHeader>
              <CardContent className="space-y-3">
                <ROIRow label="Biaya Agent per Bulan" value="Rp 45.000.000" />
                <ROIRow label="Total Kasus Diproses" value="156 kasus" />
                <ROIRow label="Cost per Recovery" value="Rp 288.462" highlight />
                <ROIRow label="Cost per First Transaction" value="Rp 505.618" />
              </CardContent>
            </Card>

            <Card variant="elevated">
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <TrendingUp className="h-5 w-5" />
                  Revenue Impact
                </CardTitle>
              </CardHeader>
              <CardContent className="space-y-3">
                <ROIRow label="Rata-rata Revenue/User" value="Rp 2.500.000" />
                <ROIRow label="Transaksi Pertama Baru" value="89 user" />
                <ROIRow label="Est. Revenue Recovery" value="Rp 222.500.000" highlight />
                <ROIRow label="ROI Recovery Agent" value="4.9x" highlight />
              </CardContent>
            </Card>

            <Card variant="elevated">
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <Users className="h-5 w-5" />
                  CAC Improvement
                </CardTitle>
              </CardHeader>
              <CardContent className="space-y-3">
                <ROIRow label="CAC Sebelum Recovery" value="Rp 166.667" />
                <ROIRow label="CAC Sesudah Recovery" value="Rp 125.000" />
                <ROIRow label="Penghematan CAC" value="Rp 41.667 (25%)" highlight />
                <ROIRow label="Payback Period" value="1.2 bulan" />
              </CardContent>
            </Card>
          </div>

          {/* Assumptions */}
          <Card variant="elevated" className="border-amber-200 bg-amber-50">
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <AlertCircle className="h-5 w-5 text-amber-600" />
                Asumsi Perhitungan (Simulasi)
              </CardTitle>
            </CardHeader>
            <CardContent className="space-y-2 text-sm text-slate-700">
              <p>• Semua angka di atas adalah <strong>simulasi/demo</strong> untuk keperluan hackathon.</p>
              <p>• CAC dihitung dari biaya marketing total dibagi install (brief: 100 install).</p>
              <p>• Revenue per user diasumsikan Rp 2.500.000 (simulasi).</p>
              <p>• Biaya agent: Rp 45.000.000/bulan (estimasi infrastruktur + ops).</p>
              <p>• Payback period = Biaya agent / (Revenue recovery - Biaya agent) per bulan.</p>
            </CardContent>
          </Card>
        </TabsContent>
      </Tabs>
    </div>
  );
}

interface RecoveryReasonRowProps {
  reason: string;
  total: number;
  recovered: number;
  rate: number;
}

function RecoveryReasonRow({ reason, total, recovered, rate }: RecoveryReasonRowProps) {
  return (
    <div className="flex items-center justify-between py-2 border-b border-slate-100 last:border-0">
      <div className="flex items-center gap-3">
        <div className="w-2 h-2 rounded-full bg-brand-500" />
        <span className="text-sm text-slate-700">{reason}</span>
      </div>
      <div className="flex items-center gap-4 text-sm">
        <span className="text-slate-500">{recovered}/{total}</span>
        <span className="font-medium text-brand-600">{rate.toFixed(1)}%</span>
        <div className="w-24 h-2 bg-slate-200 rounded-full overflow-hidden">
          <div className="h-full bg-brand-600" style={{ width: `${rate}%` }} />
        </div>
      </div>
    </div>
  );
}

interface ComparisonMetricProps {
  label: string;
  before: number;
  after: number;
}

function ComparisonMetric({ label, before, after }: ComparisonMetricProps) {
  const diff = after - before;
  const isPositive = diff >= 0;

  return (
    <div className="text-center p-4 rounded-lg bg-slate-50">
      <p className="text-xs text-slate-500 uppercase tracking-wider mb-1">{label}</p>
      <div className="flex items-center justify-center gap-2 mb-2">
        <span className="text-2xl font-bold text-slate-900">{before.toFixed(1)}%</span>
        <ArrowRight className="h-5 w-5 text-slate-400" />
        <span className="text-2xl font-bold text-brand-600">{after.toFixed(1)}%</span>
      </div>
      <span className={cn('inline-flex items-center gap-1 px-2 py-1 rounded-full text-xs font-medium', isPositive ? 'bg-emerald-100 text-emerald-700' : 'bg-red-100 text-red-700')}>
        {isPositive ? <TrendingUp className="h-3 w-3" /> : <TrendingDown className="h-3 w-3" />}
        {Math.abs(diff).toFixed(1)}%
      </span>
    </div>
  );
}

interface PriorityRecoveryRowProps {
  priority: string;
  total: number;
  recovered: number;
  avg_time: number;
}

function PriorityRecoveryRow({ priority, total, recovered, avg_time }: PriorityRecoveryRowProps) {
  const rate = total > 0 ? (recovered / total) * 100 : 0;
  const colors = {
    P0: 'bg-red-100 text-red-700 border-red-200',
    P1: 'bg-orange-100 text-orange-700 border-orange-200',
    P2: 'bg-amber-100 text-amber-700 border-amber-200',
    P3: 'bg-blue-100 text-blue-700 border-blue-200',
  };

  return (
    <div className="p-4 rounded-lg border" style={{ borderColor: colors[priority as keyof typeof colors]?.replace('text-', 'border-').replace('700', '200') }}>
      <div className="flex items-center justify-between mb-2">
        <span className={cn('px-2 py-1 rounded-full text-xs font-medium border', colors[priority as keyof typeof colors] || '')}>
          {priority}
        </span>
        <span className="font-medium text-brand-600">{rate.toFixed(1)}%</span>
      </div>
      <div className="text-sm text-slate-600">{recovered} dari {total} kasus dipulihkan</div>
      <div className="text-xs text-slate-500 mt-1">Rata-rata {avg_time} hari</div>
    </div>
  );
}

interface RiskRecoveryRowProps {
  risk: 'low' | 'medium' | 'high';
  total: number;
  recovered: number;
}

function RiskRecoveryRow({ risk, total, recovered }: RiskRecoveryRowProps) {
  const rate = total > 0 ? (recovered / total) * 100 : 0;
  const colors = {
    low: 'bg-emerald-100 text-emerald-700 border-emerald-200',
    medium: 'bg-amber-100 text-amber-700 border-amber-200',
    high: 'bg-red-100 text-red-700 border-red-200',
  };
  const labels = { low: 'Rendah', medium: 'Sedang', high: 'Tinggi' };

  return (
    <div className="p-4 rounded-lg border" style={{ borderColor: colors[risk].replace('text-', 'border-').replace('700', '200') }}>
      <div className="flex items-center justify-between mb-2">
        <span className={cn('px-2 py-1 rounded-full text-xs font-medium border', colors[risk])}>
          {labels[risk]}
        </span>
        <span className="font-medium text-brand-600">{rate.toFixed(1)}%</span>
      </div>
      <div className="text-sm text-slate-600">{recovered} dari {total} kasus dipulihkan</div>
      <div className="w-full h-2 bg-slate-200 rounded-full overflow-hidden mt-2">
        <div className="h-full" style={{ width: `${rate}%`, backgroundColor: colors[risk].replace('text-', 'bg-').replace('700', '500') }} />
      </div>
    </div>
  );
}

interface TimeMetricProps {
  label: string;
  value: string;
  icon: React.ReactNode;
  color: string;
}

function TimeMetric({ label, value, icon, color }: TimeMetricProps) {
  return (
    <div className="text-center p-4 rounded-lg bg-slate-50">
      <div className={cn('inline-flex items-center justify-center p-3 rounded-lg mb-3', color)}>
        {icon}
      </div>
      <p className="text-xl font-bold text-slate-900">{value}</p>
      <p className="text-xs text-slate-500">{label}</p>
    </div>
  );
}

interface ROIRowProps {
  label: string;
  value: string;
  highlight?: boolean;
}

function ROIRow({ label, value, highlight }: ROIRowProps) {
  return (
    <div className="flex items-center justify-between py-2 border-b border-slate-100 last:border-0">
      <span className="text-sm text-slate-600">{label}</span>
      <span className={cn('font-medium', highlight && 'text-brand-600 text-lg')}>{value}</span>
    </div>
  );
}