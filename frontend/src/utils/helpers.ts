/** Utility functions */

import { clsx, type ClassValue } from 'clsx';
import { twMerge } from 'tailwind-merge';
import { format, formatDistanceToNow, parseISO } from 'date-fns';
import { id } from 'date-fns/locale';
import type { RecoveryState, FraudRisk, Priority, ReasonCode, ApplicantStatus, ValueState } from '@/types/api';

/** Merge Tailwind classes */
export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

/** Format date for display */
export function formatDate(dateString: string | null | undefined, options?: { time?: boolean }): string {
  if (!dateString) return '-';
  try {
    const date = parseISO(dateString);
    if (options?.time) {
      return format(date, 'dd MMM yyyy HH:mm', { locale: id });
    }
    return format(date, 'dd MMM yyyy', { locale: id });
  } catch {
    return '-';
  }
}

/** Format date time for display */
export function formatDateTime(dateString: string | null | undefined): string {
  return formatDate(dateString, { time: true });
}

/** Format currency (IDR) */
export function formatCurrency(amount: number | null | undefined): string {
  if (amount === null || amount === undefined) return '-';
  return new Intl.NumberFormat('id-ID', {
    style: 'currency',
    currency: 'IDR',
    minimumFractionDigits: 0,
    maximumFractionDigits: 0,
  }).format(amount);
}

/** Format relative time (e.g., "2 jam yang lalu") */
export function formatRelativeTime(dateString: string | null | undefined): string {
  if (!dateString) return '-';
  try {
    const date = parseISO(dateString);
    return formatDistanceToNow(date, { addSuffix: true, locale: id });
  } catch {
    return '-';
  }
}

/** Get recovery state badge classes */
export function getRecoveryStateClasses(state: RecoveryState | null | undefined): string {
  const base = 'inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium';
  const classes: Record<RecoveryState, string> = {
    detected: 'bg-slate-100 text-slate-700',
    agent_contacted: 'bg-blue-100 text-blue-700',
    guided_resubmission: 'bg-amber-100 text-amber-800',
    awaiting_resubmission: 'bg-amber-100 text-amber-800',
    revalidation_pending: 'bg-violet-100 text-violet-700',
    funding_guidance: 'bg-blue-100 text-blue-700',
    first_transaction_pending: 'bg-indigo-100 text-indigo-700',
    human_review: 'bg-orange-100 text-orange-800',
    resolved: 'bg-emerald-100 text-emerald-700',
    opted_out: 'bg-slate-100 text-slate-500',
  };
  return cn(base, classes[state || 'detected']);
}

/** Get recovery state label */
export function getRecoveryStateLabel(state: RecoveryState | null | undefined): string {
  const labels: Record<RecoveryState, string> = {
    detected: 'Terdeteksi',
    agent_contacted: 'Agen Dihubungi',
    guided_resubmission: 'Pandu Unggah Ulang',
    awaiting_resubmission: 'Menunggu Unggah Ulang',
    revalidation_pending: 'Validasi Ulang',
    funding_guidance: 'Panduan Pendanaan',
    first_transaction_pending: 'Menunggu Transaksi Pertama',
    human_review: 'Review Staf',
    resolved: 'Selesai',
    opted_out: 'Berhenti Pesan',
  };
  return labels[state || 'detected'];
}

/** Get fraud risk badge classes */
export function getFraudRiskClasses(risk: FraudRisk | null | undefined): string {
  const base = 'inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium';
  if (!risk) return cn(base, 'bg-slate-100 text-slate-500');

  const classes: Record<FraudRisk, string> = {
    low: 'bg-emerald-100 text-emerald-700',
    medium: 'bg-amber-100 text-amber-800',
    high: 'bg-red-100 text-red-700',
  };

  return cn(base, classes[risk]);
}

/** Get fraud risk label */
export function getFraudRiskLabel(risk: FraudRisk | null | undefined): string {
  const labels: Record<FraudRisk, string> = {
    low: 'Rendah',
    medium: 'Sedang',
    high: 'Tinggi',
  };
  return labels[risk || 'low'];
}

/** Get fraud risk label (alias for getFraudRiskLabel) */
export function getRiskLabel(risk: FraudRisk | null | undefined): string {
  return getFraudRiskLabel(risk);
}

/** Get reason label */
export function getReasonLabel(code: ReasonCode | null | undefined): string {
  return getReasonCodeLabel(code);
}

/** Get priority badge classes */
export function getPriorityClasses(priority: Priority | null | undefined): string {
  const base = 'inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium';
  if (!priority) return cn(base, 'bg-slate-100 text-slate-500');

  const classes: Record<Priority, string> = {
    P0: 'bg-red-100 text-red-700',
    P1: 'bg-orange-100 text-orange-700',
    P2: 'bg-amber-100 text-amber-700',
    P3: 'bg-blue-100 text-blue-700',
  };
  return cn(base, classes[priority]);
}

/** Get priority label */
export function getPriorityLabel(priority: Priority | null | undefined): string {
  const labels: Record<Priority, string> = {
    P0: 'Kritis',
    P1: 'Tinggi',
    P2: 'Sedang',
    P3: 'Rendah',
  };
  return labels[priority || 'P3'];
}

/** Get applicant status badge classes */
export function getApplicantStatusClasses(status: ApplicantStatus | null | undefined): string {
  const base = 'inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium';
  if (!status) return cn(base, 'bg-slate-100 text-slate-500');

  const classes: Record<ApplicantStatus, string> = {
    registered: 'bg-slate-100 text-slate-700',
    kyc_started: 'bg-blue-100 text-blue-700',
    kyc_completed: 'bg-indigo-100 text-indigo-700',
    kyc_approved: 'bg-emerald-100 text-emerald-700',
    kyc_rejected: 'bg-red-100 text-red-700',
    first_transaction_pending: 'bg-amber-100 text-amber-700',
    first_transaction_completed: 'bg-emerald-100 text-emerald-700',
    opted_out: 'bg-slate-100 text-slate-500',
  };
  return cn(base, classes[status]);
}

/** Get applicant status label */
export function getApplicantStatusLabel(status: ApplicantStatus | null | undefined): string {
  const labels: Record<ApplicantStatus, string> = {
    registered: 'Terdaftar',
    kyc_started: 'Mulai KYC',
    kyc_completed: 'KYC Selesai',
    kyc_approved: 'KYC Disetujui',
    kyc_rejected: 'KYC Ditolak',
    first_transaction_pending: 'Menunggu Transaksi 1',
    first_transaction_completed: 'Transaksi 1 Selesai',
    opted_out: 'Berhenti Pesan',
  };
  return labels[status || 'registered'];
}

/** Get reason code label */
export function getReasonCodeLabel(code: ReasonCode | null | undefined): string {
  const labels: Record<ReasonCode, string> = {
    KTP_BLURRY: 'Foto KTP kurang jelas',
    SELFIE_BLURRY: 'Foto selfie kurang jelas',
    NPWP_MISMATCH: 'Data NPWP tidak cocok',
    BANK_INFO_MISMATCH: 'Informasi bank tidak cocok',
    KYC_STUCK: 'Proses KYC macet',
    APPROVED_NO_FUNDING: 'Disetujui belum mendanai',
    FUNDED_NO_FIRST_TRANSACTION: 'Sudah mendanai belum transaksi',
  };
  return labels[code || 'KTP_BLURRY'];
}

/** Get value state badge classes */
export function getValueStateClasses(state: ValueState | null | undefined): string {
  const base = 'inline-flex items-center px-2 py-0.5 rounded text-xs font-medium';
  if (!state) return cn(base, 'bg-slate-100 text-slate-500');

  const classes: Record<ValueState, string> = {
    available: 'bg-emerald-100 text-emerald-700',
    unavailable: 'bg-slate-100 text-slate-500',
  };
  return cn(base, classes[state]);
}

/** Format number with Indonesian locale */
export function formatNumber(num: number | null | undefined): string {
  if (num === null || num === undefined) return '-';
  return new Intl.NumberFormat('id-ID').format(num);
}

/** Format percentage */
export function formatPercentage(num: number | null | undefined): string {
  if (num === null || num === undefined) return '-';
  return `${num.toFixed(2)}%`;
}

/** Truncate text */
export function truncate(text: string, maxLength: number): string {
  if (text.length <= maxLength) return text;
  return text.slice(0, maxLength - 3) + '...';
}

/** Get initials from name */
export function getInitials(name: string): string {
  return name
    .split(' ')
    .map((part) => part[0])
    .join('')
    .toUpperCase()
    .slice(0, 2);
}

/** Debounce function */
export function debounce<T extends (...args: unknown[]) => unknown>(
  fn: T,
  delay: number
): (...args: Parameters<T>) => void {
  let timeoutId: ReturnType<typeof setTimeout>;
  return (...args: Parameters<T>) => {
    clearTimeout(timeoutId);
    timeoutId = setTimeout(() => fn(...args), delay);
  };
}

/** Sleep utility */
export function sleep(ms: number): Promise<void> {
  return new Promise((resolve) => setTimeout(resolve, ms));
}