/** Case Table component */

import { cn, getRecoveryStateClasses, getRecoveryStateLabel, getFraudRiskClasses, getPriorityClasses, getReasonCodeLabel, getFraudRiskLabel, getApplicantStatusLabel } from '@/utils/helpers';
import type { ApplicantListItem, UserRole } from '@/types/api';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import { Eye } from 'lucide-react';

export interface CaseTableProps {
  rows: ApplicantListItem[];
  loading?: boolean;
  emptyMessage?: string;
  onRowClick?: (row: ApplicantListItem) => void;
  role?: UserRole;
  className?: string;
}

export function CaseTable({
  rows,
  loading = false,
  emptyMessage = 'Tidak ada kasus recovery ditemukan',
  onRowClick,
  role = 'cs_kyc_staff',
  className
}: CaseTableProps) {
  if (loading) {
    return (
      <div className="space-y-3" role="status" aria-label="Memuat data">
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
        <svg className="mx-auto h-12 w-12 text-slate-300" fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
        </svg>
        <p className="mt-4 text-slate-500">{emptyMessage}</p>
      </div>
    );
  }

  const showFraudRisk = role === 'cs_kyc_staff';

  return (
    <div className={cn('overflow-x-auto', className)}>
      <table className="w-full" role="table">
        <thead>
          <tr className="border-b border-slate-200">
            <th className="px-4 py-3 text-left text-xs font-semibold text-slate-500 uppercase tracking-wider">Case Ref</th>
            <th className="px-4 py-3 text-left text-xs font-semibold text-slate-500 uppercase tracking-wider">External Ref</th>
            <th className="px-4 py-3 text-left text-xs font-semibold text-slate-500 uppercase tracking-wider">Pendaftar</th>
            <th className="px-4 py-3 text-left text-xs font-semibold text-slate-500 uppercase tracking-wider">Status</th>
            <th className="px-4 py-3 text-left text-xs font-semibold text-slate-500 uppercase tracking-wider">Alasan</th>
            <th className="px-4 py-3 text-left text-xs font-semibold text-slate-500 uppercase tracking-wider">Score</th>
            {showFraudRisk && (
              <th className="px-4 py-3 text-left text-xs font-semibold text-slate-500 uppercase tracking-wider">Risk</th>
            )}
            <th className="px-4 py-3 text-left text-xs font-semibold text-slate-500 uppercase tracking-wider">Priority</th>
            <th className="px-4 py-3 text-right text-xs font-semibold text-slate-500 uppercase tracking-wider">Aksi</th>
          </tr>
        </thead>
        <tbody className="divide-y divide-slate-100">
          {rows.map((row) => (
            <tr
              key={row.id}
              className={cn(
                'hover:bg-slate-50 transition-colors',
                onRowClick && 'cursor-pointer'
              )}
              onClick={() => onRowClick?.(row)}
            >
              <td className="px-4 py-3">
                <span className="font-mono text-sm font-medium text-brand-700">{row.recovery_case_ref || '-'}</span>
              </td>
              <td className="px-4 py-3">
                <span className="text-sm text-slate-500 font-mono">{row.external_ref}</span>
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
                <Badge variant="neutral" className={getRecoveryStateClasses(row.recovery_state)}>
                  {row.recovery_state ? getRecoveryStateLabel(row.recovery_state) : getApplicantStatusLabel(row.status)}
                </Badge>
              </td>
              <td className="px-4 py-3">
                {row.reason_code ? (
                  <Badge variant="info">{getReasonCodeLabel(row.reason_code)}</Badge>
                ) : (
                  <span className="text-slate-400">-</span>
                )}
              </td>
              <td className="px-4 py-3">
                <span className="text-slate-400">-</span>
              </td>
              {showFraudRisk && (
                <td className="px-4 py-3">
                  <Badge variant="neutral" className={getFraudRiskClasses(row.fraud_risk)}>
                    {row.fraud_risk ? getFraudRiskLabel(row.fraud_risk) : '-'}
                  </Badge>
                </td>
              )}
              <td className="px-4 py-3">
                <Badge variant="neutral" className={getPriorityClasses(row.priority)}>
                  {row.priority || '-'}
                </Badge>
              </td>
              <td className="px-4 py-3 text-right">
                {onRowClick && (
                  <Button variant="ghost" size="sm" aria-label={`Lihat detail ${row.full_name}`}>
                    <Eye className="h-4 w-4" />
                    <span className="hidden sm:inline">Detail</span>
                  </Button>
                )}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}