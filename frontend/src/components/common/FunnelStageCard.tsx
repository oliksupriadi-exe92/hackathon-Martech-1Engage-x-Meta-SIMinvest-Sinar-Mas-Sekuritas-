/** Funnel Stage Card component */

import { cn } from '@/utils/helpers';
import { formatNumber, formatPercentage, getValueStateClasses } from '@/utils/helpers';

export interface FunnelStageCardProps {
  name: string;
  count: number | null;
  valueState: 'available' | 'unavailable';
  denominator: number | null;
  rate: number | null;
  isSimulation: boolean;
  className?: string;
  onClick?: () => void;
}

export function FunnelStageCard({
  name,
  count,
  valueState,
  denominator,
  rate,
  isSimulation,
  className,
  onClick
}: FunnelStageCardProps) {
  return (
    <div
      className={cn(
        'p-4 rounded-xl bg-white border border-slate-100 transition-all',
        'hover:border-slate-200 hover:shadow-sm',
        onClick && 'cursor-pointer',
        className
      )}
      onClick={onClick}
      role={onClick ? 'button' : undefined}
      tabIndex={onClick ? 0 : undefined}
      onKeyDown={(e) => { if (onClick && (e.key === 'Enter' || e.key === ' ')) { e.preventDefault(); onClick(); } }}
    >
      <div className="flex items-start justify-between gap-2">
        <div className="flex-1 min-w-0">
          <p className="text-xs font-medium text-slate-500 uppercase tracking-wider mb-1">
            {name}
          </p>
          <div className="flex items-baseline gap-2 flex-wrap">
            <span className="text-2xl font-bold text-slate-900">{formatNumber(count)}</span>
            <span className={getValueStateClasses(valueState)}>
              {valueState === 'available' ? 'Tersedia' : 'Belum tersedia'}
            </span>
          </div>
        </div>
      </div>

      {(denominator || rate !== null) && (
        <div className="mt-3 pt-3 border-t border-slate-100 space-y-1">
          {denominator && (
            <p className="text-xs text-slate-500">
              Denominator: <span className="font-medium text-slate-700">{formatNumber(denominator)}</span>
            </p>
          )}
          {rate !== null && rate !== undefined && (
            <p className="text-xs text-slate-500">
              Rate: <span className="font-medium text-slate-700">{formatPercentage(rate)}</span>
            </p>
          )}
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
    </div>
  );
}