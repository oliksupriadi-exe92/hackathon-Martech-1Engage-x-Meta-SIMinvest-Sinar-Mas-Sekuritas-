/** Simulation Banner component */

import { cn } from '@/utils/helpers';

export interface SimulationBannerProps {
  variant?: 'banner' | 'inline';
  text?: string;
  className?: string;
}

export function SimulationBanner({ variant = 'banner', text = 'Data simulasi', className }: SimulationBannerProps) {
  if (variant === 'inline') {
    return (
      <span className={cn('inline-flex items-center px-2 py-0.5 rounded text-xs font-medium bg-amber-50 text-amber-800', className)}>
        <span className="relative flex h-1.5 w-1.5 mr-1.5">
          <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-amber-400 opacity-75" />
          <span className="relative inline-flex rounded-full h-1.5 w-1.5 bg-amber-500" />
        </span>
        {text}
      </span>
    );
  }

  return (
    <div className={cn('flex items-center justify-between px-4 py-2 bg-amber-50 border-b border-amber-100', className)}>
      <div className="flex items-center gap-2">
        <span className="relative flex h-2 w-2">
          <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-amber-400 opacity-75" />
          <span className="relative inline-flex rounded-full h-2 w-2 bg-amber-500" />
        </span>
        <span className="text-sm font-medium text-amber-800">{text}</span>
      </div>
      <span className="text-xs text-amber-600">Semua data, skor, dan metrik adalah simulasi untuk keperluan demo hackathon</span>
    </div>
  );
}