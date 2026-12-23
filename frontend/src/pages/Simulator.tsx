/** WhatsApp Simulator Page */

import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { cn } from '@/utils/helpers';
import {
  SimulationBanner,
  ChatBubble,
  ChatActionButtons,
  RecoveryStatusBadge,
  ReasonTag,
} from '@/components/common';
import { Card, CardHeader, CardTitle, CardContent, CardFooter } from '@/components/ui/Card';
import { Button } from '@/components/ui/Button';
import { Input } from '@/components/ui/Input';
import { Select } from '@/components/ui/Select';
import { useApplicants, useRecoveryCase, useSendMessage, useKYCResubmission, useEscalateCase, useSimulatorWebhook } from '@/hooks/useApi';

import {
  getApplicantStatusClasses,
  getApplicantStatusLabel,
} from '@/utils/helpers';
import type { RecoveryState, WhatsAppMessage } from '@/types/api';
import { Send, MessageSquare, FileText, HelpCircle, XCircle, ArrowLeft, RefreshCw } from 'lucide-react';

export function Simulator() {
  const navigate = useNavigate();
  const { data: applicants, loading: applicantsLoading, error: applicantsError, refetch: refetchApplicants } = useApplicants();

  const [selectedApplicantId, setSelectedApplicantId] = useState<string>('');
  const [messageText, setMessageText] = useState('');
  const [webhookPayload, setWebhookPayload] = useState<string>('');
  const [showPayload, setShowPayload] = useState(false);

  const selectedApplicant = applicants?.items?.find((a) => a.id === selectedApplicantId);
  const caseId = selectedApplicant?.recovery_case_id || '';

  const { data: recoveryCase, loading: caseLoading, error: caseError, refetch: refetchCase } = useRecoveryCase(caseId ?? null);

  const { execute: sendMessage, loading: sendingMessage } = useSendMessage();
  const { execute: submitResubmission, loading: resubmitting } = useKYCResubmission();
  const { execute: escalateCase, loading: escalating } = useEscalateCase();
  const { execute: sendWebhook, loading: sendingWebhook } = useSimulatorWebhook();

  const messages: WhatsAppMessage[] = recoveryCase?.messages ?? [];
  const isLoading = applicantsLoading || caseLoading;

  if (applicantsError) {
    return (
      <div className="space-y-4">
        <SimulationBanner />
        <div className="text-center py-12">
          <p className="text-red-600">Gagal memuat daftar pendaftar</p>
          <p className="text-slate-500 mt-1">{applicantsError.message}</p>
          <Button variant="primary" onClick={refetchApplicants} className="mt-4">Coba Lagi</Button>
        </div>
      </div>
    );
  }

  if (caseError) {
    return (
      <div className="space-y-4">
        <SimulationBanner />
        <div className="text-center py-12">
          <p className="text-red-600">Gagal memuat detail kasus</p>
          <p className="text-slate-500 mt-1">{caseError.message}</p>
          <Button variant="primary" onClick={() => setSelectedApplicantId('')} className="mt-4">Pilih Pendaftar Lain</Button>
        </div>
      </div>
    );
  }

  const handleSendMessage = async () => {
    if (!caseId || !messageText.trim()) return;
    try {
      await sendMessage(caseId, { sender_type: 'agent', content: messageText, idempotency_key: `msg_${Date.now()}` });
      setMessageText('');
      await refetchCase();
    } catch {
      // error already logged by api interceptor
    }
  };

  const handleUploadKTP = async () => {
    if (!selectedApplicant) return;
    try {
      await submitResubmission(selectedApplicant.id, {
        document_type: 'ktp',
        file_ref: `dummy/${selectedApplicant.external_ref}/ktp-clear.jpg`,
        quality_check: 'clear',
      });
      await refetchCase();
    } catch {
      // error logged by api interceptor
    }
  };

  const handleEscalate = async () => {
    if (!caseId) return;
    try {
      await escalateCase(caseId, 'Permintaan bantuan staf melalui WhatsApp Simulator');
      await refetchCase();
    } catch {
      // error logged by api interceptor
    }
  };

  const handleOptOut = async () => {
    if (!caseId || !selectedApplicant) return;
    const conversationId = recoveryCase?.conversation?.id || crypto.randomUUID();
    await sendWebhook({
      event_id: `evt_${Date.now()}_${Math.random().toString(36).slice(2, 11)}`,
      idempotency_key: `idem_${Date.now()}_${Math.random().toString(36).slice(2, 11)}`,
      channel: 'whatsapp_simulator',
      event_type: 'opt_out',
      conversation_id: conversationId,
      applicant_id: selectedApplicant.id,
      payload: {},
      occurred_at: new Date().toISOString(),
    });
    await refetchCase();
  };

  const handleChatAction = async (action: string) => {
    if (!caseId || !selectedApplicant) return;
    const conversationId = recoveryCase?.conversation?.id || crypto.randomUUID();
    await sendWebhook({
      event_id: `evt_${Date.now()}_${Math.random().toString(36).slice(2, 11)}`,
      idempotency_key: `idem_${Date.now()}_${Math.random().toString(36).slice(2, 11)}`,
      channel: 'whatsapp_simulator',
      event_type: 'button_clicked',
      conversation_id: conversationId,
      applicant_id: selectedApplicant.id,
      payload: { action_key: action },
      occurred_at: new Date().toISOString(),
    });
    await refetchCase();
  };

  const caseRef = recoveryCase?.case_ref || (selectedApplicant?.recovery_case_ref || '-');
  const applicantStatus = selectedApplicant?.status;
  const recoveryState = recoveryCase?.state;

  useEffect(() => {
    setWebhookPayload('');
  }, [caseId]);

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div className="flex items-center gap-3">
          <Button variant="ghost" size="sm" onClick={() => navigate('/cases')} leftIcon={<ArrowLeft className="h-4 w-4" />}>
            Kembali
          </Button>
          <div>
            <h1 className="text-2xl font-bold text-slate-900">WhatsApp Simulator</h1>
            <p className="text-slate-500 mt-1">
              Simulasi chat WhatsApp untuk kasus <span className="font-mono text-brand-700">{caseRef}</span>
            </p>
          </div>
        </div>
        <Button variant="secondary" onClick={refetchCase} disabled={isLoading || !caseId} leftIcon={<RefreshCw className="h-4 w-4" />}>
          Refresh
        </Button>
      </div>

      <SimulationBanner />

      {isLoading && (
        <div className="flex justify-center py-12">
          <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-brand-600" />
        </div>
      )}

      {!isLoading && (
        <>
          {/* Pilih Pendaftar */}
          <Card variant="elevated" padding="lg">
            <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
              <div className="flex-1 min-w-0">
                <label className="block text-sm font-medium text-slate-700 mb-2">Pilih Pendaftar</label>
                <Select
                  value={selectedApplicantId}
                  onChange={(e) => {
                    setSelectedApplicantId(e.target.value);
                    setWebhookPayload('');
                  }}
                  options={[
                    { value: '', label: '— Pilih Pendaftar —' },
                    ...(applicants?.items || [])
                      .filter((a) => Boolean(a.recovery_case_id))
                      .map((a) => ({ value: a.id, label: `${a.full_name} (${a.external_ref})` })),
                  ]}
                  className="w-full"
                  disabled={isLoading}
                />
                <p className="text-xs text-slate-500 mt-1">
                  Hanya pendaftar yang memiliki kasus recovery yang ditampilkan.
                </p>
              </div>
              {selectedApplicant && (
                <div className="flex flex-col gap-2 text-sm">
                  <div className="flex items-center gap-2">
                    <span className="font-medium">Nama:</span> <span>{selectedApplicant.full_name}</span>
                  </div>
                  <div className="flex items-center gap-2">
                    <span className="font-medium">Referensi:</span> <span className="font-mono">{selectedApplicant.external_ref}</span>
                  </div>
                  <div className="flex items-center gap-2">
                    <span className="font-medium">Status Pendaftar:</span>
                    <span className={cn('px-2 py-0.5 rounded text-xs font-medium', getApplicantStatusClasses(applicantStatus))}>
                      {getApplicantStatusLabel(applicantStatus)}
                    </span>
                  </div>
                </div>
              )}
            </div>
          </Card>

          {/* Info Kasus */}
          {selectedApplicant && recoveryCase && (
            <Card variant="elevated" padding="lg">
              <div className="flex flex-wrap gap-4 items-start">
                <div className="flex flex-col gap-1">
                  <span className="text-xs font-medium text-slate-500 uppercase tracking-wider">Case Ref</span>
                  <span className="font-mono font-medium text-brand-700">{recoveryCase.case_ref}</span>
                </div>
                <div className="flex flex-col gap-1">
                  <span className="text-xs font-medium text-slate-500 uppercase tracking-wider">Status Pendaftar</span>
                  <span className={cn('px-2 py-0.5 rounded text-xs font-medium', getApplicantStatusClasses(applicantStatus))}>
                    {getApplicantStatusLabel(applicantStatus)}
                  </span>
                </div>
                <div className="flex flex-col gap-1">
                  <span className="text-xs font-medium text-slate-500 uppercase tracking-wider">Recovery State</span>
                  <RecoveryStatusBadge state={recoveryState} size="sm" />
                </div>
                <div className="flex flex-col gap-1">
                  <span className="text-xs font-medium text-slate-500 uppercase tracking-wider">Alasan</span>
                  {recoveryCase.reason_code ? (
                    <ReasonTag reasonCode={recoveryCase.reason_code} size="sm" />
                  ) : (
                    <span className="text-slate-400 text-xs">-</span>
                  )}
                </div>
              </div>
            </Card>
          )}

          {/* Chat WhatsApp */}
          {selectedApplicant && recoveryCase && (
            <Card variant="elevated" className="h-[600px] flex flex-col">
              <CardHeader className="flex flex-row items-center justify-between">
                <CardTitle className="flex items-center gap-2">
                  <MessageSquare className="h-5 w-5" />
                  Chat WhatsApp
                </CardTitle>
                <span className="text-xs text-slate-500">Data simulasi</span>
              </CardHeader>
              <CardContent className="flex-1 overflow-y-auto space-y-3 p-4">
                {messages.length > 0 ? (
                  messages.map((msg) => (
                    <ChatBubble
                      key={msg.id}
                      direction={msg.direction}
                      senderType={msg.sender_type}
                      content={msg.content}
                      sentAt={msg.sent_at}
                      deliveryStatus={msg.delivery_status}
                      isInternal={msg.is_internal}
                      templateKey={msg.template_key}
                    />
                  ))
                ) : (
                  <div className="text-center py-8 text-slate-500">
                    <p>Belum ada percakapan</p>
                  </div>
                )}
              </CardContent>
              <CardFooter className="border-t p-4">
                <div className="space-y-3">
                  <div className="flex gap-2">
                    <Input
                      value={messageText}
                      onChange={(e) => setMessageText(e.target.value)}
                      placeholder="Ketik pesan simulasi..."
                      disabled={sendingMessage || !caseId}
                    />
                    <Button
                      variant="primary"
                      onClick={handleSendMessage}
                      disabled={sendingMessage || !caseId || !messageText.trim()}
                      leftIcon={<Send className="h-4 w-4" />}
                    >
                      Kirim
                    </Button>
                  </div>

                  <div className="flex flex-wrap gap-2">
                    <Button
                      variant="outline"
                      size="sm"
                      onClick={handleUploadKTP}
                      disabled={resubmitting || !selectedApplicant}
                      leftIcon={<FileText className="h-4 w-4" />}
                    >
                      {resubmitting ? 'Mengirim...' : 'Unggah KTP Dummy'}
                    </Button>
                    <Button
                      variant="outline"
                      size="sm"
                      onClick={handleEscalate}
                      disabled={escalating || !caseId}
                      leftIcon={<HelpCircle className="h-4 w-4" />}
                    >
                      {escalating ? 'Mengirim...' : 'Bantuan Staf'}
                    </Button>
                    <Button
                      variant="outline"
                      size="sm"
                      onClick={handleOptOut}
                      disabled={sendingWebhook || !caseId}
                      leftIcon={<XCircle className="h-4 w-4" />}
                    >
                      Berhenti Pesan
                    </Button>
                  </div>

                  <ChatActionButtons
                    actions={getAvailableActions(recoveryState, recoveryCase?.fraud_risk ?? null)}
                    disabled={sendingWebhook || !caseId}
                    onAction={handleChatAction}
                  />

                  <p className="text-xs text-slate-500">
                    Catatan: jangan kirim OTP, PIN, atau password melalui chat. Semua ini simulasi.
                  </p>
                </div>
              </CardFooter>
            </Card>
          )}

          {/* Webhook Payload */}
          {webhookPayload && (
            <Card variant="elevated">
              <CardHeader className="flex flex-row items-center justify-between">
                <CardTitle>Payload Webhook Terakhir</CardTitle>
                <Button variant="ghost" size="sm" onClick={() => setShowPayload(!showPayload)}>
                  {showPayload ? <XCircle className="h-4 w-4" /> : <FileText className="h-4 w-4" />}
                </Button>
              </CardHeader>
              {showPayload && (
                <CardContent>
                  <pre className="bg-slate-900 text-slate-100 p-4 rounded-lg overflow-x-auto text-sm max-h-96">
                    {webhookPayload}
                  </pre>
                </CardContent>
              )}
            </Card>
          )}
        </>
      )}
    </div>
  );
}

function getAvailableActions(state: RecoveryState | null | undefined, fraudRisk: string | null | undefined): ('resubmit_document' | 'funding_guidance' | 'first_transaction_guidance' | 'request_human' | 'opt_out')[] {
  const actions: ('resubmit_document' | 'funding_guidance' | 'first_transaction_guidance' | 'request_human' | 'opt_out')[] = ['opt_out'];

  if (state === 'detected' || state === 'agent_contacted' || state === 'guided_resubmission' || state === 'awaiting_resubmission') {
    actions.unshift('resubmit_document');
  }
  if (state === 'funding_guidance') {
    actions.unshift('funding_guidance');
  }
  if (state === 'first_transaction_pending') {
    actions.unshift('first_transaction_guidance');
  }
  if (state === 'human_review' || fraudRisk === 'high') {
    actions.unshift('request_human');
  }

  return actions;
}
