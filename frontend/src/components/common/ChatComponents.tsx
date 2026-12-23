/** Chat Components: ChatBubble, ChatActionButtons, UploadSimulation */

import React from 'react';
import { cn, formatDate } from '@/utils/helpers';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import {
  Upload,
  User,
  Bot,
  Shield,
  AlertCircle,
  Check,
  Clock,
  Send,
  FileText,
  HelpCircle,
  XCircle
} from 'lucide-react';

/** Chat Bubble */
export interface ChatBubbleProps {
  direction: 'inbound' | 'outbound';
  senderType: 'applicant' | 'agent' | 'staff' | 'system';
  content: string;
  sentAt: string;
  deliveryStatus?: 'simulated' | 'sent' | 'delivered' | 'failed';
  isInternal?: boolean;
  templateKey?: string | null;
  showAvatar?: boolean;
}

export function ChatBubble({
  direction,
  senderType,
  content,
  sentAt,
  deliveryStatus = 'simulated',
  isInternal = false,
  templateKey,
  showAvatar = true,
}: ChatBubbleProps) {
  const isOutbound = direction === 'outbound';
  const isAgent = senderType === 'agent';
  const isStaff = senderType === 'staff';
  const isSystem = senderType === 'system';
  const isApplicant = senderType === 'applicant';

  const getBubbleClasses = () => {
    const base = 'max-w-[75%] px-4 py-2.5 rounded-2xl';
    if (isOutbound) {
      if (isAgent) return `${base} bg-brand-100 text-slate-900 rounded-tr-sm`;
      if (isStaff) return `${base} bg-orange-100 text-slate-900 rounded-tr-sm border border-orange-200`;
      return `${base} bg-brand-600 text-white rounded-tr-sm`;
    } else {
      if (isApplicant) return `${base} bg-slate-100 text-slate-900 rounded-tl-sm`;
      if (isSystem) return `${base} bg-amber-50 text-slate-700 rounded-tl-sm border border-amber-200`;
      return `${base} bg-slate-100 text-slate-900 rounded-tl-sm`;
    }
  };

  const getSenderInfo = () => {
    if (isAgent) return { label: 'SIM Recovery Agent', icon: Bot, color: 'text-brand-600' };
    if (isStaff) return { label: 'Staf CS/KYC', icon: Shield, color: 'text-orange-600' };
    if (isSystem) return { label: 'Sistem', icon: AlertCircle, color: 'text-amber-600' };
    return { label: 'Pendaftar', icon: User, color: 'text-slate-600' };
  };

  const { label, icon: SenderIcon, color } = getSenderInfo();

  return (
    <div className={cn('flex gap-2 mb-3', isOutbound ? 'justify-end' : 'justify-start')}>
      {!isOutbound && showAvatar && (
        <div className="flex-shrink-0 w-8 h-8 rounded-full bg-slate-200 flex items-center justify-center text-slate-600 text-xs font-medium">
          <SenderIcon className="h-4 w-4" />
        </div>
      )}

      <div className={cn('flex flex-col', isOutbound ? 'items-end' : 'items-start', isOutbound ? 'mr-2' : 'ml-2')}>
        <div className={cn('flex items-center gap-1.5 mb-1', isOutbound ? 'flex-row-reverse' : '')}>
          {!isOutbound && (
            <span className={cn('text-xs font-medium', color)}>{label}</span>
          )}
          <span className="text-xs text-slate-400">{formatDate(sentAt, { time: true })}</span>
          {isInternal && (
            <Badge variant="neutral" className="bg-orange-100 text-orange-700 text-xs px-1.5 py-0.5">
              Internal
            </Badge>
          )}
        </div>

        <div className={getBubbleClasses()}>
          <p className="whitespace-pre-wrap break-words">{content}</p>
          {templateKey && (
            <p className="mt-1 text-xs text-slate-500 italic">Template: {templateKey}</p>
          )}
        </div>

        <div className={cn('flex items-center gap-1.5 mt-1', isOutbound ? 'justify-end' : '')}>
          {isOutbound && (
            <>
              <span className="text-xs text-slate-400">{formatDate(sentAt, { time: true })}</span>
              {deliveryStatus && (
                <span className={cn('flex items-center gap-0.5 text-xs',
                  deliveryStatus === 'simulated' && 'text-blue-500',
                  deliveryStatus === 'sent' && 'text-slate-500',
                  deliveryStatus === 'delivered' && 'text-emerald-500',
                  deliveryStatus === 'failed' && 'text-red-500'
                )}>
                  {deliveryStatus === 'simulated' && <Clock className="h-3 w-3" />}
                  {deliveryStatus === 'sent' && <Send className="h-3 w-3" />}
                  {deliveryStatus === 'delivered' && <Check className="h-3 w-3" />}
                  {deliveryStatus === 'failed' && <XCircle className="h-3 w-3" />}
                </span>
              )}
            </>
          )}
        </div>
      </div>

      {isOutbound && showAvatar && (
        <div className="flex-shrink-0 w-8 h-8 rounded-full flex items-center justify-center text-xs font-medium"
             style={{ backgroundColor: isAgent ? '#DBEAFE' : isStaff ? '#FFEDD5' : '#E2E8F0' }}
        >
          <SenderIcon className="h-4 w-4" style={{ color: isAgent ? '#1D4ED8' : isStaff ? '#EA580C' : '#64748B' }} />
        </div>
      )}
    </div>
  );
}

/** Chat Action Buttons */
export interface ChatActionButtonsProps {
  actions: ('resubmit_document' | 'funding_guidance' | 'first_transaction_guidance' | 'request_human' | 'opt_out')[];
  disabled?: boolean;
  onAction: (action: string) => void;
  showOptOut?: boolean;
  className?: string;
}

const ACTION_CONFIG = {
  resubmit_document: { label: 'Unggah ulang', icon: Upload, variant: 'primary' as const },
  funding_guidance: { label: 'Lihat panduan', icon: FileText, variant: 'primary' as const },
  first_transaction_guidance: { label: 'Panduan transaksi', icon: FileText, variant: 'primary' as const },
  request_human: { label: 'Bantuan staf', icon: HelpCircle, variant: 'secondary' as const },
  opt_out: { label: 'Berhenti pesan', icon: XCircle, variant: 'ghost' as const },
};

export function ChatActionButtons({ actions, disabled, onAction, showOptOut = true, className }: ChatActionButtonsProps) {
  const filteredActions = showOptOut ? actions : actions.filter(a => a !== 'opt_out');

  return (
    <div className={cn('flex flex-wrap gap-2 mt-3', className)} role="group" aria-label="Aksi chat">
      {filteredActions.map((action) => {
        const config = ACTION_CONFIG[action];
        return (
          <Button
            key={action}
            variant={config.variant}
            size="sm"
            onClick={() => onAction(action)}
            disabled={disabled}
            leftIcon={<config.icon className="h-4 w-4" />}
          >
            {config.label}
          </Button>
        );
      })}
    </div>
  );
}

/** Upload Simulation */
export interface UploadSimulationProps {
  documentType: 'ktp' | 'selfie' | 'npwp' | 'bank_statement';
  accept?: string;
  onSubmit: (file: File) => void;
  disabled?: boolean;
  simulationOnly?: boolean;
  className?: string;
}

export function UploadSimulation({ documentType, accept = 'image/*,.pdf', onSubmit, disabled, simulationOnly, className }: UploadSimulationProps) {
  const fileInputRef = React.useRef<HTMLInputElement>(null);
  const [selectedFile, setSelectedFile] = React.useState<File | null>(null);

  const handleFileChange = (event: React.ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0];
    if (file) {
      setSelectedFile(file);
    }
  };

  const handleSubmit = () => {
    if (selectedFile) {
      onSubmit(selectedFile);
      setSelectedFile(null);
      if (fileInputRef.current) fileInputRef.current.value = '';
    }
  };

  const docTypeLabels = {
    ktp: 'KTP',
    selfie: 'Selfie',
    npwp: 'NPWP',
    bank_statement: 'Rekening Bank',
  };

  return (
    <div className={cn('p-3 rounded-lg bg-slate-50 border border-slate-200', className)}>
      <div className="flex items-center justify-between mb-2">
        <span className="text-sm font-medium text-slate-700">Unggah {docTypeLabels[documentType]} (Dummy)</span>
        {simulationOnly && (
          <Badge variant="neutral" className="bg-amber-100 text-amber-800 text-xs">
            Simulasi
          </Badge>
        )}
      </div>

      <div className="flex items-center gap-2">
        <label className="flex-1 cursor-pointer">
          <input
            ref={fileInputRef}
            type="file"
            accept={accept}
            onChange={handleFileChange}
            disabled={disabled}
            className="sr-only"
          />
          <Button
            variant="outline"
            size="sm"
            leftIcon={<Upload className="h-4 w-4" />}
            disabled={disabled}
          >
            {selectedFile ? selectedFile.name : 'Pilih file'}
          </Button>
        </label>

        <Button
          size="sm"
          onClick={handleSubmit}
          disabled={disabled || !selectedFile}
          leftIcon={<Send className="h-4 w-4" />}
        >
          Kirim
        </Button>
      </div>

      <p className="mt-2 text-xs text-slate-500">
        {simulationOnly ? 'File dummy untuk simulasi saja. Data tidak disimpan secara permanen.' : 'Format: JPG, PNG, PDF. Maks 5MB.'}
      </p>
    </div>
  );
}