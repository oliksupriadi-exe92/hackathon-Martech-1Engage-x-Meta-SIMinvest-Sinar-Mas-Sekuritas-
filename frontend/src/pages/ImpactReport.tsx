/** Laporan Dampak Page (Halaman 6) */
import { useState } from 'react';
import { SimulationBanner, ImpactCard, BeforeAfterFunnel } from '@/components/common';
import { Card, CardContent } from '@/components/ui/Card';
import { Button } from '@/components/ui/Button';
import { Select } from '@/components/ui/Select';
import { useImpactReport } from '@/hooks/useApi';
import { cn } from '@/utils/helpers';
import type { FunnelStage } from '@/types/api';
import { RefreshCw, AlertCircle } from 'lucide-react';

const COHORTS = [
  { value: 'simulation', label: 'Simulasi' },
];

/** Baseline dari brief/seed (UI_DEMO.md §1.8) — nilai sebelum recovery. */
const BEFORE_STAGES: FunnelStage[] = [
  { name: 'Install', count: 100, value_state: 'available', denominator: null, rate: null },
  { name: 'Homepage', count: 42, value_state: 'available', denominator: 100, rate: 42 },
  { name: 'Mulai KYC', count: 9, value_state: 'available', denominator: 42, rate: 21.43 },
  { name: 'Selesai KYC', count: 7, value_state: 'available', denominator: 9, rate: 77.78 },
  { name: 'Disetujui', count: 5, value_state: 'available', denominator: 7, rate: 71.43 },
  { name: 'Transaksi Pertama', count: 3, value_state: 'available', denominator: 5, rate: 60 },
];

export function ImpactReport() {
  const [cohort, setCohort] = useState('simulation');
  const { data: impactData, loading, error, refetch } = useImpactReport();

  if (error) {
    return (
      <div className="space-y-4">
        <SimulationBanner />
        <div className="text-center py-12">
          <AlertCircle className="h-12 w-12 text-red-400 mx-auto mb-4" />
          <h3 className="text-lg font-medium text-slate-900">Gagal memuat laporan dampak</h3>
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
          <h1 className="text-2xl font-bold text-slate-900">Laporan Dampak</h1>
          <p className="text-slate-500 mt-1">
            Perbandingan baseline brief/seed dengan cohort setelah recovery
          </p>
        </div>
        <div className="flex items-center gap-3">
          <Select
            value={cohort}
            onChange={(e) => setCohort(e.target.value)}
            options={COHORTS.map((c) => ({ value: c.value, label: c.label }))}
            className="w-48"
            disabled={loading}
          />
          <Button variant="secondary" onClick={refetch} disabled={loading} leftIcon={<RefreshCw className="h-4 w-4" />}>
            Refresh
          </Button>
        </div>
      </div>

      <SimulationBanner />

      {/* Cohort info */}
      <Card variant="elevated" padding="lg" className="mb-4">
        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
          <div>
            <p className="text-sm font-medium text-slate-900">Cohort</p>
            <p className="text-sm text-slate-500 font-mono">{impactData?.cohort || cohort}</p>
          </div>
          <p className="text-xs text-slate-500">
            Data simulasi — nilai <span className="font-medium">AFTER</span> ditampilkan sebagai{" "}
            <span className="font-medium">Belum tersedia</span> sampai event cohort after tersedia.
          </p>
        </div>
      </Card>

      {/* Impact Cards — metrik before / after */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <ImpactCard
          title="KYC Completion"
          before="77,78%"
          numerator={7}
          denominator={9}
          label="deskriptif simulasi"
          isSimulation={true}
        />
        <ImpactCard
          title="Recovery Ditolak"
          before="Belum tersedia"
          label="seed"
          isSimulation={true}
        />
        <ImpactCard
          title="First Transaction"
          before="60%"
          numerator={3}
          denominator={5}
          label="deskriptif simulasi"
          isSimulation={true}
        />
        <ImpactCard
          title="CAC per User"
          before="Rp166.667"
          label="brief"
          isSimulation={true}
        />
      </div>

      {/* Before / After Funnel */}
      <Card variant="elevated">
        <CardContent className="p-4">
          <BeforeAfterFunnel
            beforeStages={BEFORE_STAGES}
            afterStages={[]}
            afterAvailable={false}
            warning="Data cohort after belum tersedia. Jalankan simulasi demo untuk menghasilkan data after."
          />
        </CardContent>
      </Card>

      {/* Warning dari backend */}
      {impactData?.warning && (
        <Card variant="outlined" className="border-amber-200 bg-amber-50">
          <CardContent className="p-4">
            <div className={cn('flex items-start gap-2')}>
              <AlertCircle className="h-5 w-5 text-amber-600 flex-shrink-0 mt-0.5" />
              <p className="text-sm text-amber-800">{impactData.warning}</p>
            </div>
          </CardContent>
        </Card>
      )}
    </div>
  );
}
