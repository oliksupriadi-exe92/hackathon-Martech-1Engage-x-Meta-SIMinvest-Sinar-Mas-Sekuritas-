/** Impact Card, Before/After Funnel, Staff Decision Modal, Empty/Error State */

import { cn, formatNumber } from '@/utils/helpers';
import type { FunnelStage } from '@/types/api';
import { Card, CardContent } from '@/components/ui/Card';
import { Button } from '@/components/ui/Button';
import { Badge } from '@/components/ui/Badge';
import { Modal } from '@/components/ui/Modal';
import { AlertCircle, CheckCircle, XCircle, Info } from 'lucide-react';
import { useState } from 'react';

/** Impact Card */
export interface ImpactCardProps {
  title: string;
  before: string | number;
  after?: string | number;
  numerator?: number;
  denominator?: number;
  label: 'brief' | 'seed' | 'deskriptif simulasi' | 'asumsi';
  isSimulation: boolean;
  className?: string;
}

export function ImpactCard({ title, before, after, numerator, denominator, label, isSimulation, className }: ImpactCardProps) {
  const labelStyles = {
    brief: 'bg-blue-100 text-blue-700',
    seed: 'bg-emerald-100 text-emerald-700',
    'deskriptif simulasi': 'bg-amber-100 text-amber-800',
    asumsi: 'bg-violet-100 text-violet-700',
  };

  return (
    <Card variant="outlined" className={cn('h-full', className)}>
      <CardContent className="p-4">
        <div className="flex items-start justify-between gap-2 mb-3">
          <h3 className="font-medium text-slate-900 text-sm">{title}</h3>
          <Badge variant="neutral" className={cn('text-xs', labelStyles[label])}>
            {label}
          </Badge>
        </div>

        <div className="grid grid-cols-2 gap-4 mb-3">
          <div>
            <p className="text-xs text-slate-500 uppercase tracking-wider mb-1">Before</p>
            <p className="text-2xl font-bold text-slate-900">{before}</p>
          </div>
          <div>
            <p className="text-xs text-slate-500 uppercase tracking-wider mb-1">After</p>
            <p className={cn('text-2xl font-bold', after === 'Belum tersedia' || after === undefined ? 'text-slate-400' : 'text-brand-700')}>
              {after ?? 'Belum tersedia'}
            </p>
          </div>
        </div>

        {(numerator !== undefined && denominator !== undefined) && (
          <div className="p-2 rounded bg-slate-50 text-xs text-slate-600">
            {formatNumber(numerator)} / {formatNumber(denominator)}
          </div>
        )}

        {isSimulation && (
          <p className="mt-2 text-xs text-amber-600 flex items-center gap-1">
            <span className="relative flex h-1.5 w-1.5">
              <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-amber-400 opacity-75" />
              <span className="relative inline-flex rounded-full h-1.5 w-1.5 bg-amber-500" />
            </span>
            Simulasi
          </p>
        )}
      </CardContent>
    </Card>
  );
}

/** Before/After Funnel */
export interface BeforeAfterFunnelProps {
  beforeStages: FunnelStage[];
  afterStages: FunnelStage[];
  afterAvailable: boolean;
  warning?: string;
  className?: string;
}

export function BeforeAfterFunnel({ beforeStages, afterStages, afterAvailable, warning, className }: BeforeAfterFunnelProps) {
  return (
    <div className={cn('space-y-4', className)}>
      {warning && (
        <div className="p-3 rounded-lg bg-amber-50 border border-amber-200 flex items-start gap-2">
          <AlertCircle className="h-5 w-5 text-amber-600 flex-shrink-0 mt-0.5" />
          <p className="text-sm text-amber-800">{warning}</p>
        </div>
      )}

      <div className="overflow-x-auto">
        <table className="w-full text-sm" role="table">
          <thead>
            <tr className="border-b border-slate-200">
              <th className="px-3 py-2 text-left text-xs font-semibold text-slate-500 uppercase tracking-wider">Tahap</th>
              <th className="px-3 py-2 text-center text-xs font-semibold text-slate-500 uppercase tracking-wider">Before (Brief/Seed)</th>
              <th className="px-3 py-2 text-center text-xs font-semibold text-slate-500 uppercase tracking-wider">After (Recovery Cohort)</th>
              <th className="px-3 py-2 text-center text-xs font-semibold text-slate-500 uppercase tracking-wider">Perubahan</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {beforeStages.map((before, index) => {
              const after = afterStages[index];
              const beforeCount = before.count ?? 0;
              const afterCount = after?.count ?? 0;
              const change = afterCount - beforeCount;
              const changePct = beforeCount > 0 ? ((change / beforeCount) * 100).toFixed(1) : 'N/A';

              return (
                <tr key={before.name} className="hover:bg-slate-50">
                  <td className="px-3 py-2 font-medium text-slate-900">{before.name}</td>
                  <td className="px-3 py-2 text-center font-mono text-slate-700">{formatNumber(beforeCount)}</td>
                  <td className="px-3 py-2 text-center font-mono">
                    {afterAvailable ? (
                      <span className={cn('font-medium', afterCount > beforeCount ? 'text-emerald-700' : afterCount < beforeCount ? 'text-red-700' : 'text-slate-700')}>
                        {formatNumber(afterCount)}
                      </span>
                    ) : (
                      <span className="text-slate-400 italic">Belum tersedia</span>
                    )}
                  </td>
                  <td className="px-3 py-2 text-center">
                    {afterAvailable ? (
                      <span className={cn('font-medium', change > 0 ? 'text-emerald-600' : change < 0 ? 'text-red-600' : 'text-slate-600')}>
                        {change >= 0 ? '+' : ''}{formatNumber(change)} ({changePct}%)
                      </span>
                    ) : (
                      <span className="text-slate-400 italic">—</span>
                    )}
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>

      {!afterAvailable && (
        <div className="text-center py-4 text-slate-500">
          <Info className="h-8 w-8 mx-auto text-slate-300 mb-2" />
          <p>Data cohort after belum tersedia. Jalankan simulasi demo untuk menghasilkan data.</p>
        </div>
      )}
    </div>
  );
}

/** Staff Decision Modal */
export interface StaffDecisionModalProps {
  caseId: string;
  isOpen: boolean;
  onClose: () => void;
  onSubmit: (decision: 'approve_recovery' | 'request_more_info' | 'close_case' | 'allow_recovery', note: string) => void;
  allowedDecisions: ('approve_recovery' | 'request_more_info' | 'close_case' | 'allow_recovery')[];
  requiresNote: boolean;
  isLoading?: boolean;
}

const DECISION_CONFIG = {
  approve_recovery: { label: 'Setujui Recovery', description: 'Izinkan recovery otomatis dilanjutkan', icon: CheckCircle, variant: 'primary' as const },
  allow_recovery: { label: 'Izinkan Recovery', description: 'Staf mengizinkan recovery dilanjutkan', icon: CheckCircle, variant: 'primary' as const },
  request_more_info: { label: 'Minta Info Tambahan', description: 'Butuh informasi lebih dari pendaftar/staf', icon: Info, variant: 'secondary' as const },
  close_case: { label: 'Tutup Kasus', description: 'Tutup kasus tanpa recovery lebih lanjut', icon: XCircle, variant: 'danger' as const },
};

export function StaffDecisionModal({
  caseId,
  isOpen,
  onClose,
  onSubmit,
  allowedDecisions,
  requiresNote,
  isLoading
}: StaffDecisionModalProps) {
  const [selectedDecision, setSelectedDecision] = useState<StaffDecisionModalProps['allowedDecisions'][0] | null>(null);
  const [note, setNote] = useState('');

  const handleConfirm = () => {
    if (selectedDecision && (!requiresDecisionNote(selectedDecision) || note.trim())) {
      onSubmit(selectedDecision, note);
    }
  };

  const requiresDecisionNote = (decision: string) => {
    return requiresNote || decision === 'request_more_info' || decision === 'close_case';
  };

  if (!isOpen) return null;

  return (
    <Modal
      isOpen={isOpen}
      onClose={onClose}
      title="Keputusan Staf"
      description={`Kasus: ${caseId} - Pilih keputusan dan isi catatan`}
      size="lg"
    >
      <div className="space-y-4">
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
          {allowedDecisions.map((decision) => {
            const config = DECISION_CONFIG[decision];
            return (
              <button
                key={decision}
                type="button"
                onClick={() => setSelectedDecision(decision)}
                className={cn(
                  'p-4 rounded-lg border-2 text-left transition-all',
                  selectedDecision === decision
                    ? `border-${config.variant === 'danger' ? 'red' : config.variant === 'primary' ? 'brand' : 'slate'}-500 bg-${config.variant === 'danger' ? 'red' : config.variant === 'primary' ? 'brand' : 'slate'}-50`
                    : 'border-slate-200 hover:border-slate-300'
                )}
              >
                <div className="flex items-start gap-3">
                  <config.icon className={cn('h-5 w-5 flex-shrink-0 mt-0.5',
                    selectedDecision === decision
                      ? `text-${config.variant === 'danger' ? 'red' : config.variant === 'primary' ? 'brand' : 'slate'}-600`
                      : 'text-slate-400'
                  )} />
                  <div>
                    <p className="font-medium text-slate-900">{config.label}</p>
                    <p className="text-xs text-slate-500">{config.description}</p>
                  </div>
                </div>
              </button>
            );
          })}
        </div>

        {(requiresNote || (selectedDecision && requiresDecisionNote(selectedDecision))) && (
          <div>
            <label className="block text-sm font-medium text-slate-700 mb-1">
              Catatan keputusan <span className="text-red-500">*</span>
            </label>
            <textarea
              value={note}
              onChange={(e) => setNote(e.target.value)}
              rows={3}
              className="w-full px-3 py-2 border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-brand-500 focus:border-transparent text-sm"
              placeholder="Tulis alasan keputusan..."
              required
            />
          </div>
        )}

        <div className="flex justify-end gap-2 pt-2">
          <Button variant="secondary" onClick={onClose} disabled={isLoading}>
            Batal
          </Button>
          <Button
            variant={selectedDecision && DECISION_CONFIG[selectedDecision]?.variant === 'danger' ? 'danger' : 'primary'}
            onClick={handleConfirm}
            disabled={isLoading || !selectedDecision || (requiresDecisionNote(selectedDecision) && !note.trim())}
          >
            {isLoading ? 'Memproses...' : 'Simpan Keputusan'}
          </Button>
        </div>
      </div>
    </Modal>
  );
}

/** Empty/Error State */
export interface EmptyErrorStateProps {
  type: 'empty' | 'error' | 'loading';
  title: string;
  description?: string;
  actionLabel?: string;
  onAction?: () => void;
  icon?: React.ReactNode;
}

const DEFAULT_ICONS = {
  empty: (
    <svg className="mx-auto h-12 w-12 text-slate-300" fill="none" stroke="currentColor" viewBox="0 0 24 24">
      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
    </svg>
  ),
  error: (
    <AlertCircle className="h-12 w-12 text-red-400 mx-auto" />
  ),
  loading: (
    <div className="animate-spin rounded-full h-12 w-12 border-3 border-slate-200 border-t-brand-600 mx-auto" />
  ),
};

export function EmptyErrorState({ type, title, description, actionLabel, onAction, icon }: EmptyErrorStateProps) {
  return (
    <div className="flex flex-col items-center justify-center py-12 px-4 text-center">
      {icon || DEFAULT_ICONS[type]}
      <h3 className="mt-4 text-lg font-medium text-slate-900">{title}</h3>
      {description && (
        <p className="mt-2 text-slate-500 max-w-md">{description}</p>
      )}
      {actionLabel && onAction && (
        <Button variant="primary" className="mt-4" onClick={onAction}>
          {actionLabel}
        </Button>
      )}
    </div>
  );
}