/** Funnel Chart component */

import { cn } from '@/utils/helpers';
import { formatNumber, formatPercentage, getValueStateClasses } from '@/utils/helpers';
import type { FunnelStage } from '@/types/api';

export interface FunnelChartProps {
  stages: FunnelStage[];
  showRates?: boolean;
  onStageClick?: (stage: FunnelStage) => void;
  className?: string;
}

export function FunnelChart({ stages, showRates = true, onStageClick, className }: FunnelChartProps) {
  const maxCount = Math.max(...stages.map(s => s.count || 0), 1);

  return (
    <div className={cn('space-y-3', className)} role="list" aria-label="Funnel stages">
      {stages.map((stage, index) => (
        <div
          key={stage.name}
          className={cn(
            'flex items-center gap-4 p-3 rounded-lg bg-white border border-slate-100 transition-all',
            'hover:bg-slate-50 hover:border-slate-200',
            onStageClick && 'cursor-pointer'
          )}
          role="listitem"
          onClick={() => onStageClick?.(stage)}
          tabIndex={onStageClick ? 0 : undefined}
          onKeyDown={(e) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); onStageClick?.(stage); } }}
        >
          {/* Stage number */}
          <div className="flex-shrink-0 w-8 text-center text-sm font-medium text-slate-500">
            {index + 1}
          </div>

          {/* Stage name */}
          <div className="flex-1 min-w-0">
            <div className="flex items-center gap-2">
              <span className="font-medium text-slate-900 truncate">{stage.name}</span>
              <span className={getValueStateClasses(stage.value_state)}>
                {stage.value_state === 'available' ? 'Tersedia' : 'Belum tersedia'}
              </span>
            </div>
            {stage.denominator && (
              <p className="text-xs text-slate-500 mt-0.5">
                dari {formatNumber(stage.denominator)} {stage.name.toLowerCase()}
              </p>
            )}
          </div>

          {/* Bar visualization */}
          <div className="flex-1 max-w-xs min-w-0">
            <div className="h-3 bg-slate-100 rounded-full overflow-hidden">
              <div
                className="h-full bg-brand-600 rounded-full transition-all duration-500"
                style={{ width: `${((stage.count || 0) / maxCount) * 100}%` }}
                role="img"
                aria-label={`${stage.name}: ${formatNumber(stage.count)}`}
              />
            </div>
          </div>

          {/* Count and rate */}
          <div className="flex-shrink-0 w-32 text-right">
            <div className="font-semibold text-slate-900">{formatNumber(stage.count)}</div>
            {showRates && stage.rate !== null && stage.rate !== undefined && (
              <div className="text-xs text-slate-500">{formatPercentage(stage.rate)}</div>
            )}
          </div>
        </div>
      ))}
    </div>
  );
}