/** Recovery Queue Table component */
import { cn } from '@/utils/helpers';
import type { ApplicantListItem, UserRole } from '@/types/api';
import { Button } from '@/components/ui/Button';
import { PriorityBadge, RiskBadge, ReasonTag } from '@/components/common';
import { ArrowRight } from 'lucide-react';
import { formatRelativeTime } from '@/utils/helpers';

export interface RecoveryQueueTableProps {
  rows: ApplicantListItem[];
  loading?: boolean;
  onTakeOver: (applicant: ApplicantListItem) => void;
  onViewDetail?: (applicant: ApplicantListItem) => void;
  role?: UserRole;
}

export function RecoveryQueueTable({
  rows,
  loading = false,
  onTakeOver,
  onViewDetail,
  role = 'cs_kyc_staff',
}: RecoveryQueueTableProps) {
  if (loading) {
    return (
      <div className="space-y-3" role="status" aria-label="Memuat antrian recovery">
        {[...Array(5)].map((_, i) => (
          <div key={i} className="animate-pulse">
            <div className="h-12 bg-slate-100 rounded-lg" />
          </div>
        ))}
      </div>
    );
  }

  if (rows.length === 0) {
    return (
      <div className="text-center py-12">
        <p className="text-slate-500">Tidak ada kasus di antrian recovery</p>
      </div>
    );
  }

  const showFraudRisk = role === 'cs_kyc_staff';

  return (
    <div className={cn('overflow-x-auto', 'border border-slate-200 rounded-xl')}>
      <table className="w-full text-sm" role="table">
        <thead>
          <tr className="border-b border-slate-200 bg-slate-50">
            <th className="px-4 py-3 text-left text-xs font-semibold text-slate-500 uppercase tracking-wider">Prioritas</th>
            <th className="px-4 py-3 text-left text-xs font-semibold text-slate-500 uppercase tracking-wider">Case</th>
            <th className="px-4 py-3 text-left text-xs font-semibold text-slate-500 uppercase tracking-wider">Pendaftar</th>
            <th className="px-4 py-3 text-left text-xs font-semibold text-slate-500 uppercase tracking-wider">Reason Internal</th>
            {showFraudRisk && (
              <th className="px-4 py-3 text-left text-xs font-semibold text-slate-500 uppercase tracking-wider">Risk (internal)</th>
            )}
            <th className="px-4 py-3 text-left text-xs font-semibold text-slate-500 uppercase tracking-wider">Umur</th>
            <th className="px-4 py-3 text-right text-xs font-semibold text-slate-500 uppercase tracking-wider">Aksi</th>
          </tr>
        </thead>
        <tbody className="divide-y divide-slate-100">
          {rows.map((row) => (
            <tr
              key={row.id}
              className={cn('hover:bg-slate-50 transition-colors', onViewDetail && 'cursor-pointer')}
              onClick={() => onViewDetail?.(row)}
            >
              <td className="px-4 py-3">
                <PriorityBadge priority={row.priority} size="sm" />
              </td>
              <td className="px-4 py-3">
                <span className="font-mono text-sm font-medium text-brand-700">
                  {row.recovery_case_ref || '-'}
                </span>
              </td>
              <td className="px-4 py-3">
                <div className="flex items-center gap-2">
                  <div className="h-8 w-8 rounded-full bg-brand-100 flex items-center justify-center text-sm font-medium text-brand-700">
                    {row.full_name.charAt(0).toUpperCase()}
                  </div>
                  <span className="font-medium text-slate-900">{row.full_name}</span>
                </div>
              </td>
              <td className="px-4 py-3">
                {row.reason_code ? (
                  <ReasonTag reasonCode={row.reason_code} size="sm" />
                ) : (
                  <span className="text-slate-400 text-xs">-</span>
                )}
              </td>
              {showFraudRisk && (
                <td className="px-4 py-3">
                  <RiskBadge level={row.fraud_risk} internal size="sm" showLabel />
                </td>
              )}
              <td className="px-4 py-3">
                <span className="text-xs text-slate-500 font-mono">
                  {formatRelativeTime(row.created_at)}
                </span>
              </td>
              <td className="px-4 py-3 text-right">
                <Button
                  variant="outline"
                  size="sm"
                  onClick={(e) => {
                    e.stopPropagation();
                    onTakeOver(row);
                  }}
                  leftIcon={<ArrowRight className="h-3 w-3" />}
                >
                  Ambil
                </Button>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
