/** Recovery Status Badge, Risk Badge, Reason Tag, Priority Badge, Recovery Score Card */

import { cn } from '@/utils/helpers';
import { getRecoveryStateClasses, getRecoveryStateLabel, getFraudRiskClasses, getFraudRiskLabel, getPriorityClasses, getReasonCodeLabel } from '@/utils/helpers';
import type { RecoveryState, FraudRisk, Priority, ReasonCode } from '@/types/api';
import { Badge } from '@/components/ui/Badge';

/** Recovery Status Badge */
export interface RecoveryStatusBadgeProps {
  state: RecoveryState | null | undefined;
  size?: 'sm' | 'md';
  showLabel?: boolean;
}

export function RecoveryStatusBadge({ state, size = 'md', showLabel = true }: RecoveryStatusBadgeProps) {
  return (
    <Badge
      variant="neutral"
      className={cn(getRecoveryStateClasses(state), size === 'sm' && 'px-2 py-0.5 text-xs', size === 'md' && 'px-2.5 py-0.5 text-xs')}
    >
      {showLabel && state ? getRecoveryStateLabel(state) : state || '-'}
    </Badge>
  );
}

/** Risk Badge (Fraud Risk) */
export interface RiskBadgeProps {
  level: FraudRisk | null | undefined;
  internal?: boolean;
  showLabel?: boolean;
  size?: 'sm' | 'md';
}

export function RiskBadge({ level, internal = false, showLabel = true, size = 'md' }: RiskBadgeProps) {
  if (!level) return <Badge variant="neutral" className="bg-slate-100 text-slate-500">-</Badge>;

  return (
    <Badge
      variant="neutral"
      className={cn(getFraudRiskClasses(level), size === 'sm' && 'px-2 py-0.5 text-xs', size === 'md' && 'px-2.5 py-0.5 text-xs')}
    >
      {showLabel ? (internal ? `(internal) ${getFraudRiskLabel(level)}` : getFraudRiskLabel(level)) : level}
    </Badge>
  );
}

/** Reason Tag */
export interface ReasonTagProps {
  reasonCode: ReasonCode | null | undefined;
  label?: string;
  tone?: 'info' | 'warning' | 'neutral';
  size?: 'sm' | 'md';
}

export function ReasonTag({ reasonCode, label, tone = 'info', size = 'md' }: ReasonTagProps) {
  const displayLabel = label || (reasonCode ? getReasonCodeLabel(reasonCode) : '-');

  const tones = {
    info: 'bg-blue-100 text-blue-700',
    warning: 'bg-amber-100 text-amber-800',
    neutral: 'bg-slate-100 text-slate-700',
  };

  return (
    <Badge
      variant="neutral"
      className={cn(tones[tone], size === 'sm' && 'px-2 py-0.5 text-xs', size === 'md' && 'px-2.5 py-0.5 text-xs')}
    >
      {displayLabel}
    </Badge>
  );
}

/** Priority Badge */
export interface PriorityBadgeProps {
  priority: Priority | null | undefined;
  size?: 'sm' | 'md';
}

export function PriorityBadge({ priority, size = 'md' }: PriorityBadgeProps) {
  if (!priority) return <Badge variant="neutral" className="bg-slate-100 text-slate-500">-</Badge>;

  return (
    <Badge
      variant="neutral"
      className={cn(getPriorityClasses(priority), size === 'sm' && 'px-2 py-0.5 text-xs', size === 'md' && 'px-2.5 py-0.5 text-xs')}
    >
      {priority}
    </Badge>
  );
}

/** Recovery Score Card */
export interface RecoveryScoreCardProps {
  score: number | null;
  description?: string;
  isSimulation: boolean;
  className?: string;
}

export function RecoveryScoreCard({ score, description, isSimulation, className }: RecoveryScoreCardProps) {
  const getScoreColor = (s: number | null) => {
    if (s === null) return 'text-slate-400';
    if (s >= 70) return 'text-emerald-600';
    if (s >= 40) return 'text-amber-600';
    return 'text-red-600';
  };

  const getScoreBg = (s: number | null) => {
    if (s === null) return 'bg-slate-100';
    if (s >= 70) return 'bg-emerald-100';
    if (s >= 40) return 'bg-amber-100';
    return 'bg-red-100';
  };

  return (
    <div className={cn('p-4 rounded-xl border', className)}>
      <div className="flex items-baseline justify-between gap-4">
        <div>
          <p className="text-xs font-medium text-slate-500 uppercase tracking-wider">Recovery Score</p>
          <div className="flex items-baseline gap-2 mt-1">
            <span className={cn('text-3xl font-bold', getScoreColor(score))}>
              {score !== null ? score : '—'}
            </span>
            <span className="text-sm text-slate-400">/ 100</span>
          </div>
          {description && (
            <p className="mt-2 text-sm text-slate-600">{description}</p>
          )}
        </div>
        <div className="flex-shrink-0">
          <div
            className={cn('h-16 w-16 rounded-full flex items-center justify-center', getScoreBg(score))}
            role="img"
            aria-label={`Recovery score ${score !== null ? score : 'tidak tersedia'} dari 100`}
          >
            <span className={cn('text-2xl font-bold', getScoreColor(score))}>
              {score !== null ? score : '—'}
            </span>
          </div>
        </div>
      </div>

      {isSimulation && (
        <p className="mt-3 text-xs text-amber-600 flex items-center gap-1">
          <span className="relative flex h-1.5 w-1.5">
            <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-amber-400 opacity-75" />
            <span className="relative inline-flex rounded-full h-1.5 w-1.5 bg-amber-500" />
          </span>
          Skor simulasi/asumsi
        </p>
      )}
    </div>
  );
}