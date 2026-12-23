/** WhatsApp Simulator Page */

import { useState } from 'react';
import { SimulationBanner, ChatBubble, ChatActionButtons, FraudShieldPanel, RecoveryStatusBadge, PriorityBadge, RiskBadge, ReasonTag } from '@/components/common';
import { Card, CardHeader, CardTitle, CardContent, CardFooter } from '@/components/ui/Card';
import { Button } from '@/components/ui/Button';
import { Select } from '@/components/ui/Select';
import { Tabs, TabsList, TabsTrigger, TabsContent } from '@/components/ui/Tabs';
import { useApplicants, useRecoveryCases, useSimulatorWebhook, useSimulatorClassify, useSimulatorFraud, useSimulatorOrchestrate } from '@/hooks/useApi';
import { getRecoveryStateLabel } from '@/utils/helpers';
import type { RecoveryState, FraudRisk } from '@/types/api';
import { Send, Zap, Shield, FileText, MessageSquare, X, ChevronDown } from 'lucide-react';

const EVENT_TYPES: { value: string; label: string }[] = [
  { value: 'message_received', label: 'Pesan Teks' },
  { value: 'document_uploaded', label: 'Upload Dokumen (KTP)' },
  { value: 'button_clicked', label: 'Klik Tombol (Resubmit/Human/Opt-out)' },
  { value: 'opt_out', label: 'Opt-out' },
];

export function Simulator() {
  const { data: applicants } = useApplicants();
  const { data: recoveryCases } = useRecoveryCases();

  const [selectedApplicantId, setSelectedApplicantId] = useState<string>('');
  const [selectedCaseId, setSelectedCaseId] = useState<string>('');
  const [eventType, setEventType] = useState<'message_received' | 'document_uploaded' | 'button_clicked' | 'opt_out'>('message_received');
  const [messageText, setMessageText] = useState('');
  const [buttonAction, setButtonAction] = useState<'resubmit_document' | 'request_human' | 'opt_out' | 'funding_guidance' | 'first_transaction_guidance'>('resubmit_document');
  const [webhookPayload, setWebhookPayload] = useState<string>('');
  const [showPayload, setShowPayload] = useState(false);
  const [activeResultTab, setActiveResultTab] = useState<'classify' | 'fraud' | 'orchestrate'>('classify');
  const handleResultTabChange = (value: string) => setActiveResultTab(value as 'classify' | 'fraud' | 'orchestrate');

  const [classifyResult, setClassifyResult] = useState<any>(null);
  const [fraudResult, setFraudResult] = useState<any>(null);
  const [orchestrateResult, setOrchestrateResult] = useState<any>(null);

  const { execute: sendWebhook, loading: sending } = useSimulatorWebhook();
  const { execute: classify, loading: classifying } = useSimulatorClassify();
  const { execute: fraud, loading: frauding } = useSimulatorFraud();
  const { execute: orchestrate, loading: orchestrating } = useSimulatorOrchestrate();

  const selectedApplicant = applicants?.items?.find(a => a.id === selectedApplicantId);
  const selectedCase = recoveryCases?.find(c => c.id === selectedCaseId);

  const handleSendWebhook = async () => {
    if (!selectedCaseId || !selectedApplicant) return;

    // Get or create conversation for the case
    const conversationId = selectedCase?.whatsapp_conversation?.id || crypto.randomUUID();

    let payload: Record<string, unknown> = {};
    const currentEventType = eventType;

    switch (eventType) {
      case 'message_received':
        payload = { content: messageText };
        break;
      case 'document_uploaded':
        payload = { document_type: 'ktp', file_ref: 'dummy/file.jpg' };
        break;
      case 'button_clicked':
        payload = { action_key: buttonAction };
        break;
      case 'opt_out':
        payload = {};
        break;
    }

    const webhookData = {
      event_id: `evt_${Date.now()}_${Math.random().toString(36).slice(2, 11)}`,
      idempotency_key: `idem_${Date.now()}_${Math.random().toString(36).slice(2, 11)}`,
      channel: 'whatsapp_simulator' as const,
      event_type: currentEventType,
      conversation_id: conversationId,
      applicant_id: selectedApplicant.id,
      payload,
      occurred_at: new Date().toISOString(),
    };

    setWebhookPayload(JSON.stringify(webhookData, null, 2));

    await sendWebhook(webhookData);
    setMessageText('');
  };

  const handleClassify = async () => {
    if (!selectedApplicantId) return;
    const result = await classify({ applicant_id: selectedApplicantId });
    setClassifyResult(result);
  };

  const handleFraud = async () => {
    if (!selectedApplicantId) return;
    const result = await fraud({ applicant_id: selectedApplicantId });
    setFraudResult(result);
  };

  const handleOrchestrate = async () => {
    if (!selectedApplicantId) return;
    const result = await orchestrate({ applicant_id: selectedApplicantId });
    setOrchestrateResult(result);
  };

  const handleFullFlow = async () => {
    if (!selectedApplicantId) return;
    const c = await classify({ applicant_id: selectedApplicantId });
    setClassifyResult(c);
    const f = await fraud({ applicant_id: selectedApplicantId });
    setFraudResult(f);
    const o = await orchestrate({ applicant_id: selectedApplicantId });
    setOrchestrateResult(o);
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">WhatsApp Simulator</h1>
          <p className="text-slate-500 mt-1">Simulasikan alur webhook WhatsApp dan uji detection engine</p>
        </div>
      </div>

      <SimulationBanner />

      {/* Selection Panel */}
      <Card variant="elevated" padding="lg">
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          <div>
            <label className="block text-sm font-medium text-slate-700 mb-2">Pilih Pendaftar</label>
            <Select
              value={selectedApplicantId}
              onChange={(e) => setSelectedApplicantId(e.target.value)}
              options={[
                { value: '', label: '— Pilih Pendaftar —' },
                ...(applicants?.items || []).map(a => ({ value: a.id, label: `${a.full_name} (${a.email})` })),
              ]}
              className="w-full"
            />
          </div>
          <div>
            <label className="block text-sm font-medium text-slate-700 mb-2">Pilih Kasus Recovery</label>
            <Select
              value={selectedCaseId}
              onChange={(e) => setSelectedCaseId(e.target.value)}
              options={[
                { value: '', label: '— Pilih Kasus —' },
                ...(recoveryCases || []).map(c => ({ value: c.id, label: `${c.id.slice(0,8)} - ${getRecoveryStateLabel(c.state)}` })),
              ]}
              className="w-full"
              disabled={!selectedApplicantId}
            />
          </div>
          <div className="sm:col-span-2 lg:col-span-1">
            <label className="block text-sm font-medium text-slate-700 mb-2">Tipe Event</label>
            <Select
              value={eventType}
              onChange={(e) => setEventType(e.target.value as 'message_received' | 'document_uploaded' | 'button_clicked' | 'opt_out')}
              options={EVENT_TYPES}
              className="w-full"
            />
          </div>
        </div>

        {/* Applicant Info */}
        {selectedApplicant && (
          <div className="mt-4 p-4 bg-slate-50 rounded-lg">
            <div className="flex flex-wrap gap-4 text-sm">
              <span className="font-medium">Nama:</span> <span>{selectedApplicant.full_name}</span>
              <span className="font-medium">Email:</span> <span>{selectedApplicant.email}</span>
              <span className="font-medium">Telepon:</span> <span>{selectedApplicant.phone || '-'}</span>
            </div>
          </div>
        )}

        {/* Case Info */}
        {selectedCase && (
          <div className="mt-4 p-4 bg-slate-50 rounded-lg">
            <div className="flex flex-wrap gap-4 text-sm">
              <span className="font-medium">Status:</span>
              <RecoveryStatusBadge state={selectedCase.state} />
              <span className="font-medium">Prioritas:</span>
              <PriorityBadge priority={selectedCase.priority} />
              <span className="font-medium">Risiko:</span>
              <RiskBadge level={selectedCase.fraud_risk} />
              {selectedCase.reason_codes && selectedCase.reason_codes.length > 0 && (
                <>
                  <span className="font-medium">Alasan:</span>
                  <div className="flex gap-1 flex-wrap">
                    {selectedCase.reason_codes.map((code, i) => (
                      <ReasonTag key={i} reasonCode={code} />
                    ))}
                  </div>
                </>
              )}
            </div>
          </div>
        )}

        {/* Message Input */}
        <div className="mt-4 space-y-3">
          {(eventType === 'message_received') && (
            <div>
              <label className="block text-sm font-medium text-slate-700 mb-1">Pesan Teks</label>
              <textarea
                value={messageText}
                onChange={(e) => setMessageText(e.target.value)}
                placeholder="Ketik pesan simulasi..."
                className="w-full p-3 border border-slate-300 rounded-lg focus:ring-2 focus:ring-brand-500 focus:border-brand-500"
                rows={3}
              />
            </div>
          )}

          {(eventType === 'document_uploaded') && (
            <div>
              <p className="text-sm text-slate-500">Menggunakan dokumen simulasi default (KTP.pdf)</p>
            </div>
          )}

          {(eventType === 'button_clicked') && (
            <div className="space-y-3">
              <div>
                <label className="block text-sm font-medium text-slate-700 mb-1">Aksi Tombol</label>
                <Select
                  value={buttonAction}
                  onChange={(e) => setButtonAction(e.target.value as 'resubmit_document' | 'request_human' | 'opt_out' | 'funding_guidance' | 'first_transaction_guidance')}
                  options={[
                    { value: 'resubmit_document', label: 'Unggah Ulang Dokumen' },
                    { value: 'request_human', label: 'Minta Bantuan Staf' },
                    { value: 'opt_out', label: 'Berhenti Pesan (Opt-out)' },
                    { value: 'funding_guidance', label: 'Panduan Pendanaan' },
                    { value: 'first_transaction_guidance', label: 'Panduan Transaksi Pertama' },
                  ]}
                  className="w-full"
                />
              </div>
            </div>
          )}

          {(eventType === 'opt_out') && (
            <div>
              <p className="text-sm text-slate-500">User memilih berhenti menerima pesan recovery (opt-out)</p>
            </div>
          )}

          <Button
            variant="primary"
            size="lg"
            className="w-full"
            onClick={handleSendWebhook}
            disabled={sending || !selectedCaseId || (eventType === 'message_received' && !messageText.trim())}
            leftIcon={<Send className="h-4 w-4" />}
          >
            {sending ? 'Mengirim...' : 'Kirim Webhook'}
          </Button>
        </div>
      </Card>

      {/* Detection Engine Buttons */}
      <Card variant="elevated" padding="lg">
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <Zap className="h-5 w-5" />
            Detection Engine
          </CardTitle>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="flex flex-wrap gap-3">
            <Button
              variant="secondary"
              onClick={handleClassify}
              disabled={classifying || !selectedApplicantId}
              leftIcon={<FileText className="h-4 w-4" />}
            >
              {classifying ? 'Mengklasifikasi...' : 'Klasifikasi KYC'}
            </Button>
            <Button
              variant="secondary"
              onClick={handleFraud}
              disabled={frauding || !selectedApplicantId}
              leftIcon={<Shield className="h-4 w-4" />}
            >
              {frauding ? 'Menganalisis...' : 'FraudShield'}
            </Button>
            <Button
              variant="secondary"
              onClick={handleOrchestrate}
              disabled={orchestrating || !selectedApplicantId}
              leftIcon={<Zap className="h-4 w-4" />}
            >
              {orchestrating ? 'Mengorkestrasi...' : 'Orkestrasi Recovery'}
            </Button>
            <Button
              variant="primary"
              onClick={handleFullFlow}
              disabled={classifying || frauding || orchestrating || !selectedApplicantId}
              leftIcon={<Zap className="h-4 w-4" />}
            >
              {(classifying || frauding || orchestrating) ? 'Menjalankan Alur Penuh...' : 'Jalankan Alur Penuh (Seed → Classify → Fraud → Orchestrate)'}
            </Button>
          </div>

          {/* Results Tabs */}
          {(classifyResult || fraudResult || orchestrateResult) && (
            <Tabs value={activeResultTab} onValueChange={handleResultTabChange} className="mt-4">
              <TabsList className="grid w-full grid-cols-3">
                <TabsTrigger value="classify" disabled={!classifyResult}>Klasifikasi</TabsTrigger>
                <TabsTrigger value="fraud" disabled={!fraudResult}>FraudShield</TabsTrigger>
                <TabsTrigger value="orchestrate" disabled={!orchestrateResult}>Orkestrasi</TabsTrigger>
              </TabsList>

              <TabsContent value="classify" className="mt-4">
                <pre className="bg-slate-900 text-slate-100 p-4 rounded-lg overflow-x-auto text-sm max-h-96">
                  {JSON.stringify(classifyResult, null, 2)}
                </pre>
              </TabsContent>

              <TabsContent value="fraud" className="mt-4">
                {fraudResult && (
                  <FraudShieldPanel
                    classification={fraudResult.classification || 'needs_more_information'}
                    fraudRisk={fraudResult.fraud_risk}
                    signals={fraudResult.signals || []}
                    isInternal={true}
                  />
                )}
              </TabsContent>

              <TabsContent value="orchestrate" className="mt-4">
                <pre className="bg-slate-900 text-slate-100 p-4 rounded-lg overflow-x-auto text-sm max-h-96">
                  {JSON.stringify(orchestrateResult, null, 2)}
                </pre>
              </TabsContent>
            </Tabs>
          )}
        </CardContent>
      </Card>

      {/* Webhook Payload */}
      {webhookPayload && (
        <Card variant="elevated">
          <CardHeader className="flex flex-row items-center justify-between">
            <CardTitle>Payload Webhook Terkirim</CardTitle>
            <Button variant="ghost" size="sm" onClick={() => setShowPayload(!showPayload)}>
              {showPayload ? <X className="h-4 w-4" /> : <ChevronDown className="h-4 w-4" />}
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

      {/* Chat Preview (if case selected) */}
      {selectedCase && selectedCase.whatsapp_conversation?.messages && (
        <Card variant="elevated" className="h-[500px] flex flex-col">
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <MessageSquare className="h-5 w-5" />
              Preview Chat WhatsApp
            </CardTitle>
          </CardHeader>
          <CardContent className="flex-1 overflow-y-auto space-y-3">
            {selectedCase.whatsapp_conversation.messages.map((msg, i) => (
              <ChatBubble
                key={i}
                direction={msg.direction}
                senderType={msg.sender_type}
                content={msg.content}
                sentAt={msg.sent_at}
                deliveryStatus={msg.delivery_status}
                isInternal={msg.is_internal}
                templateKey={msg.template_key}
              />
            ))}
          </CardContent>
          <CardFooter className="border-t">
            <ChatActionButtons
              actions={getAvailableActions(selectedCase.state, selectedCase.fraud_risk)}
              disabled={sending}
              onAction={handleChatAction}
            />
          </CardFooter>
        </Card>
      )}
    </div>
  );
}

function getAvailableActions(state: RecoveryState, fraudRisk: FraudRisk | null): ('resubmit_document' | 'funding_guidance' | 'first_transaction_guidance' | 'request_human' | 'opt_out')[] {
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

function handleChatAction(action: string) {
  console.log('Chat action:', action);
  // Implementation would send webhook based on action
}