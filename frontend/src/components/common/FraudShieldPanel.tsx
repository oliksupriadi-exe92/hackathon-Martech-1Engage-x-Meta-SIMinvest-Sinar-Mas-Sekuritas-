/** Fraud Shield Panel component */

import { cn } from '@/utils/helpers';
import { Badge } from '@/components/ui/Badge';
import { RiskBadge } from './RecoveryBadges';
import type { FraudAssessment, FraudSignal, FraudRisk } from '@/types/api';
import { AlertTriangle, Shield, CheckCircle, XCircle, Info } from 'lucide-react';

const SEVERITY_ICONS = {
  info: Info,
  warning: AlertTriangle,
  critical: XCircle,
};

const SEVERITY_COLORS = {
  info: 'text-blue-600 bg-blue-50',
  warning: 'text-amber-600 bg-amber-50',
  critical: 'text-red-600 bg-red-50',
};

export interface FraudShieldPanelProps {
  classification: FraudAssessment['classification'];
  fraudRisk: FraudRisk;
  signals: FraudSignal[];
  isInternal?: boolean;
  className?: string;
}

export function FraudShieldPanel({ classification, fraudRisk, signals, isInternal = true, className }: FraudShieldPanelProps) {
  const classificationLabels: Record<FraudAssessment['classification'], { label: string; icon: typeof Shield; color: string }> = {
    correctable_data_issue: { label: 'Masalah data dapat diperbaiki', icon: CheckCircle, color: 'text-emerald-600 bg-emerald-50' },
    possible_identity_fraud_indicator: { label: 'Indikasi mungkin fraud identitas', icon: AlertTriangle, color: 'text-red-600 bg-red-50' },
    needs_more_information: { label: 'Perlu informasi tambahan', icon: Info, color: 'text-blue-600 bg-blue-50' },
  };

  const classificationInfo = classificationLabels[classification] || classificationLabels.needs_more_information;
  const ClassificationIcon = classificationInfo.icon;

  return (
    <div className={cn('p-4 rounded-xl border bg-slate-50', isInternal && 'border-orange-200', className)}>
      <div className="flex items-center gap-2 mb-3">
        <span className={cn('inline-flex items-center px-2 py-1 rounded-full text-xs font-medium', classificationInfo.color)}>
          <ClassificationIcon className="h-3 w-3 mr-1" />
          {classificationInfo.label}
        </span>
        {isInternal && (
          <Badge variant="neutral" className="bg-amber-100 text-amber-800 text-xs">
            Internal
          </Badge>
        )}
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 mb-3">
        <div>
          <p className="text-xs font-medium text-slate-500 uppercase tracking-wider mb-1">Fraud Risk</p>
          <RiskBadge level={fraudRisk} internal={isInternal} showLabel={true} size="md" />
        </div>
        <div>
          <p className="text-xs font-medium text-slate-500 uppercase tracking-wider mb-1">Trigger Code</p>
          <p className="font-mono text-sm text-slate-900">
            {signals[0]?.code || 'Tidak ada sinyal'}
          </p>
        </div>
      </div>

      {signals.length > 0 && (
        <div className="space-y-2">
          <p className="text-xs font-medium text-slate-500 uppercase tracking-wider">Sinyal Terdeteksi</p>
          <div className="space-y-1.5">
            {signals.map((signal, index) => {
              const SeverityIcon = SEVERITY_ICONS[signal.severity] || Info;
              return (
                <div key={index} className="flex items-start gap-2 p-2 rounded-lg bg-white border">
                  <SeverityIcon className={cn('h-4 w-4 flex-shrink-0 mt-0.5', SEVERITY_COLORS[signal.severity])} />
                  <div className="flex-1 min-w-0">
                    <p className="text-sm font-medium text-slate-900">
                      <span className="font-mono text-xs text-brand-700 mr-2">[{signal.code}]</span>
                      {signal.description}
                    </p>
                    <p className="text-xs text-slate-500 mt-0.5">Sumber: {signal.source}</p>
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      )}

      {signals.length === 0 && (
        <div className="text-center py-4 text-slate-500">
          <CheckCircle className="h-8 w-8 mx-auto text-emerald-400 mb-2" />
          <p>Tidak ada sinyal risiko tambahan terdeteksi</p>
        </div>
      )}
    </div>
  );
}