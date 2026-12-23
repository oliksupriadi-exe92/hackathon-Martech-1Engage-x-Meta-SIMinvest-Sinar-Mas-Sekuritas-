/** Case Detail Page */

import { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { SimulationBanner, RecoveryStatusBadge, PriorityBadge, RiskBadge, ReasonTag, RecoveryScoreCard, FraudShieldPanel, ChatBubble, ChatActionButtons, UploadSimulation, Timeline, StaffDecisionModal, EmptyErrorState, convertToTimelineItems } from '@/components/common';
import { Card, CardHeader, CardTitle, CardContent, CardFooter } from '@/components/ui/Card';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import { Tabs, TabsList, TabsTrigger, TabsContent } from '@/components/ui/Tabs';
import { useRecoveryCase, useSimulatorWebhook, useApplicants } from '@/hooks/useApi';
import { api } from '@/services/api';
import { cn, formatDateTime, getApplicantStatusClasses, getApplicantStatusLabel, getRecoveryStateLabel, getPriorityLabel, getRiskLabel } from '@/utils/helpers';
import type { RecoveryCaseDetail, ApplicantListItem, RecoveryState, FraudRisk, FunnelEvent } from '@/types/api';
import { ArrowLeft, AlertCircle, CheckCircle, XCircle, Clock, Shield, User, Mail, Phone, FileText, RefreshCw } from 'lucide-react';

export function CaseDetail() {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const { data: recoveryCase, loading: caseLoading, error: caseError, refetch: refetchCase } = useRecoveryCase(id || '');
  const { data: applicants } = useApplicants();
  const { execute: sendWebhook, loading: sending } = useSimulatorWebhook();

  const applicant = applicants?.items?.find((a: ApplicantListItem) => a.id === recoveryCase?.applicant.id);
  const [funnelEvents, setFunnelEvents] = useState<FunnelEvent[]>([]);

  useEffect(() => {
    if (!recoveryCase?.applicant?.id) return;
    api.getApplicantFunnelEvents(recoveryCase.applicant.id).then((res) => {
      setFunnelEvents((res.events || []) as FunnelEvent[]);
    });
  }, [recoveryCase?.applicant?.id]);

  const [activeTab, setActiveTab] = useState<string>('overview');
  const [showStaffModal, setShowStaffModal] = useState(false);
  const [staffDecision, setStaffDecision] = useState<'approve_recovery' | 'request_more_info' | 'close_case' | 'allow_recovery'>('approve_recovery');

  if (caseError) {
    return (
      <div className="space-y-4">
        <SimulationBanner />
        <EmptyErrorState
          type="error"
          title="Kasus tidak ditemukan"
          actionLabel="Kembali ke Daftar"
          onAction={() => navigate('/cases')}
        />
      </div>
    );
  }

  if (caseLoading || !recoveryCase) {
    return (
      <div className="space-y-4">
        <SimulationBanner />
        <div className="flex justify-center py-12">
          <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-brand-600" />
        </div>
      </div>
    );
  }

  const handleSendMessage = async (message: string) => {
    if (!id || !recoveryCase) return;
    const conversationId = recoveryCase.conversation?.id || crypto.randomUUID();
    await sendWebhook({
      event_id: `evt_${Date.now()}_${Math.random().toString(36).slice(2, 11)}`,
      idempotency_key: `idem_${Date.now()}_${Math.random().toString(36).slice(2, 11)}`,
      channel: 'whatsapp_simulator',
      event_type: 'message_received',
      conversation_id: conversationId,
      applicant_id: recoveryCase.applicant.id,
      payload: { content: message },
      occurred_at: new Date().toISOString(),
    });
    refetchCase();
  };

  const handleStaffDecision = async () => {
    if (!id || !recoveryCase) return;
    const conversationId = recoveryCase.conversation?.id || crypto.randomUUID();
    await sendWebhook({
      event_id: `evt_${Date.now()}_${Math.random().toString(36).slice(2, 11)}`,
      idempotency_key: `idem_${Date.now()}_${Math.random().toString(36).slice(2, 11)}`,
      channel: 'whatsapp_simulator',
      event_type: 'button_clicked',
      conversation_id: conversationId,
      applicant_id: recoveryCase.applicant.id,
      payload: { action_key: staffDecision },
      occurred_at: new Date().toISOString(),
    });
    setShowStaffModal(false);
    refetchCase();
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center gap-4">
        <Button variant="ghost" size="sm" onClick={() => navigate('/cases')} leftIcon={<ArrowLeft className="h-4 w-4" />}>
          Kembali
        </Button>
        <div className="flex-1">
          <h1 className="text-2xl font-bold text-slate-900">Detail Kasus Recovery</h1>
          <p className="text-slate-500 mt-1">Case: {recoveryCase.case_ref}</p>
        </div>
        <Button variant="secondary" onClick={refetchCase} disabled={caseLoading} leftIcon={<RefreshCw className="h-4 w-4" />}>
          Refresh
        </Button>
      </div>

      <SimulationBanner />

      {/* Top Summary Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <SummaryCard
          title="Status Recovery"
          value={getRecoveryStateLabel(recoveryCase.state)}
          icon={<CheckCircle className="h-5 w-5" />}
          iconColor="bg-emerald-100 text-emerald-600"
          badge={<RecoveryStatusBadge state={recoveryCase.state} />}
        />
        <SummaryCard
          title="Prioritas"
          value={getPriorityLabel(recoveryCase.priority)}
          icon={<AlertCircle className="h-5 w-5" />}
          iconColor="bg-amber-100 text-amber-600"
          badge={<PriorityBadge priority={recoveryCase.priority} />}
        />
        <SummaryCard
          title="Risiko Fraud"
          value={getRiskLabel(recoveryCase.fraud_risk)}
          icon={<Shield className="h-5 w-5" />}
          iconColor={recoveryCase.fraud_risk === 'high' ? 'bg-red-100 text-red-600' : recoveryCase.fraud_risk === 'medium' ? 'bg-amber-100 text-amber-600' : 'bg-emerald-100 text-emerald-600'}
          badge={<RiskBadge level={recoveryCase.fraud_risk} internal showLabel />}
        />
        <SummaryCard
          title="Recovery Score"
          value={`${recoveryCase.recovery_score || 0}%`}
          icon={<CheckCircle className="h-5 w-5" />}
          iconColor="bg-brand-100 text-brand-600"
        />
      </div>

      {/* Tabs */}
      <Tabs value={activeTab} onValueChange={setActiveTab} className="w-full">
        <TabsList className="grid w-full grid-cols-4">
          <TabsTrigger value="overview">Overview</TabsTrigger>
          <TabsTrigger value="chat">Chat WhatsApp</TabsTrigger>
          <TabsTrigger value="timeline">Timeline</TabsTrigger>
          <TabsTrigger value="fraud">FraudShield</TabsTrigger>
        </TabsList>

        {/* Overview Tab */}
        <TabsContent value="overview" className="space-y-6">
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
            {/* Left: Applicant Info + Recovery Score */}
            <div className="lg:col-span-2 space-y-6">
              <Card variant="elevated">
                <CardHeader>
                  <CardTitle className="flex items-center gap-2">
                    <User className="h-5 w-5" />
                    Info Pendaftar
                  </CardTitle>
                </CardHeader>
                <CardContent className="space-y-4">
                  {applicant && (
                    <>
                      <InfoRow label="Nama Lengkap" value={applicant.full_name} icon={<User className="h-4 w-4" />} />
                      <InfoRow label="Email" value={applicant.email} icon={<Mail className="h-4 w-4" />} />
                      <InfoRow label="Telepon" value={applicant.phone || '-'} icon={<Phone className="h-4 w-4" />} />
                      <InfoRow label="Status Pendaftar" value={getApplicantStatusLabel(applicant.status)} icon={<Badge variant="neutral" className={getApplicantStatusClasses(applicant.status)}>{getApplicantStatusLabel(applicant.status)}</Badge>} />
                      <InfoRow label="Dibuat" value={formatDateTime(applicant.created_at)} icon={<Clock className="h-4 w-4" />} />
                    </>
                  )}
                  {!applicant && <p className="text-slate-500">Data pendaftar tidak tersedia</p>}
                </CardContent>
              </Card>

              <Card variant="elevated">
                <CardHeader>
                  <CardTitle className="flex items-center gap-2">
                    <CheckCircle className="h-5 w-5" />
                    Recovery Score
                  </CardTitle>
                </CardHeader>
                <CardContent>
                  <RecoveryScoreCard
                    score={recoveryCase.recovery_score || 0}
                    description={recoveryCase.score_components ? `Model: ${recoveryCase.score_components.model_recovery_probability}%, Fraud penalty: ${recoveryCase.score_components.user_engagement_signal}%, Doc completeness: ${recoveryCase.score_components.data_completeness_signal}%, Time since rejection: ${recoveryCase.score_components.base_reason_recoverability}%` : undefined}
                    isSimulation={true}
                  />
                </CardContent>
              </Card>

              {/* KYC Rejection Reasons */}
              {recoveryCase.reason_code && (
                <Card variant="elevated">
                  <CardHeader>
                    <CardTitle className="flex items-center gap-2">
                      <XCircle className="h-5 w-5" />
                      Alasan Penolakan KYC
                    </CardTitle>
                  </CardHeader>
                  <CardContent>
                    <div className="flex flex-wrap gap-2">
                      <ReasonTag key={recoveryCase.reason_code} reasonCode={recoveryCase.reason_code} />
                    </div>
                    {recoveryCase.kyc_classification?.reason_label && (
                      <p className="text-xs text-slate-500 mt-2">
                        {recoveryCase.kyc_classification.reason_label}
                      </p>
                    )}
                  </CardContent>
                </Card>
              )}

              {/* Next Action */}
              <Card variant="elevated">
                <CardHeader>
                  <CardTitle className="flex items-center gap-2">
                    <ArrowLeft className="h-5 w-5" />
                    Tindakan Selanjutnya
                  </CardTitle>
                </CardHeader>
                <CardContent>
                  <NextActionCard nextAction={recoveryCase.fraud_assessment?.next_action} state={recoveryCase.state} />
                </CardContent>
              </Card>
            </div>

            {/* Right: Recovery Actions */}
            <div className="space-y-6">
              <Card variant="elevated">
                <CardHeader className="flex flex-row items-center justify-between">
                  <CardTitle className="flex items-center gap-2">
                    <Clock className="h-5 w-5" />
                    Aksi Recovery
                  </CardTitle>
                </CardHeader>
                <CardContent className="space-y-3">
                  {recoveryCase.recovery_actions && recoveryCase.recovery_actions.length > 0 ? (
                    recoveryCase.recovery_actions.map((action, i) => (
                      <ActionRow key={i} action={action} />
                    ))
                  ) : (
                    <p className="text-slate-500 text-sm text-center py-4">Belum ada aksi recovery</p>
                  )}
                </CardContent>
              </Card>

              {/* Staff Decision (if needs_human_review) */}
              {recoveryCase.state === 'human_review' && (
                <Card variant="elevated" className="border-amber-200 bg-amber-50">
                  <CardHeader>
                    <CardTitle className="flex items-center gap-2">
                      <AlertCircle className="h-5 w-5 text-amber-600" />
                      Butuh Keputusan Staff
                    </CardTitle>
                  </CardHeader>
                  <CardContent className="space-y-3">
                    <p className="text-sm text-slate-700">
                      Kasus ini memerlukan keputusan manual dari staff. Pilih keputusan di bawah:
                    </p>
                    <div className="flex gap-2">
                      <Button variant="primary" size="sm" onClick={() => { setStaffDecision('approve_recovery'); setShowStaffModal(true); }}>
                        Setujui
                      </Button>
                      <Button variant="secondary" size="sm" onClick={() => { setStaffDecision('request_more_info'); setShowStaffModal(true); }}>
                        Minta Info
                      </Button>
                    </div>
                  </CardContent>
                </Card>
              )}
            </div>
          </div>
        </TabsContent>

        {/* Chat Tab */}
        <TabsContent value="chat" className="space-y-4">
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
            {/* Chat History */}
            <div className="lg:col-span-2">
              <Card variant="elevated" className="h-full flex flex-col">
                <CardHeader>
                  <CardTitle className="flex items-center gap-2">
                    <FileText className="h-5 w-5" />
                    Riwayat Chat WhatsApp
                  </CardTitle>
                </CardHeader>
                <CardContent className="flex-1 overflow-y-auto max-h-[500px] space-y-3">
                  {recoveryCase.messages && recoveryCase.messages.length > 0 ? (
                    recoveryCase.messages.map((msg, i) => (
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
                    ))
                  ) : (
                    <div className="text-center py-8 text-slate-500">
                      <p>Belum ada percakapan</p>
                    </div>
                  )}
                </CardContent>
                <CardFooter className="border-t">
                  <ChatActionButtons
                    actions={getAvailableActions(recoveryCase.state, recoveryCase.fraud_risk)}
                    disabled={sending}
                    onAction={handleChatAction}
                  />
                </CardFooter>
              </Card>
            </div>

            {/* Upload Simulation */}
            <div>
              <Card variant="elevated">
                <CardHeader>
                  <CardTitle className="flex items-center gap-2">
                    <FileText className="h-5 w-5" />
                    Simulasi Upload Dokumen
                  </CardTitle>
                </CardHeader>
                <CardContent>
                  <UploadSimulation
                    documentType="ktp"
                    onSubmit={(file) => handleSendMessage(`Upload ${file.name}`)}
                    disabled={sending}
                    simulationOnly={true}
                  />
                </CardContent>
              </Card>
            </div>
          </div>
        </TabsContent>

        {/* Timeline Tab */}
        <TabsContent value="timeline" className="space-y-4">
          <Card variant="elevated">
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Clock className="h-5 w-5" />
                Timeline Lengkap
              </CardTitle>
            </CardHeader>
            <CardContent>
              <Timeline items={buildTimelineItems({ ...recoveryCase, funnel_events: funnelEvents })} />
            </CardContent>
          </Card>
        </TabsContent>

        {/* FraudShield Tab */}
        <TabsContent value="fraud" className="space-y-4">
          <Card variant="elevated">
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Shield className="h-5 w-5" />
                Analisis FraudShield
              </CardTitle>
            </CardHeader>
            <CardContent>
              <FraudShieldPanel
                classification={recoveryCase.fraud_assessment?.classification || 'needs_more_information'}
                fraudRisk={recoveryCase.fraud_risk || 'low'}
                signals={recoveryCase.fraud_assessment?.signals || []}
                isInternal={true}
              />
            </CardContent>
          </Card>
        </TabsContent>
      </Tabs>

      {/* Staff Decision Modal */}
      <StaffDecisionModal
        caseId={recoveryCase.id}
        isOpen={showStaffModal}
        onClose={() => setShowStaffModal(false)}
        onSubmit={handleStaffDecision}
        allowedDecisions={['approve_recovery', 'request_more_info', 'close_case', 'allow_recovery']}
        requiresNote={true}
        isLoading={sending}
      />
    </div>
  );
}

interface SummaryCardProps {
  title: string;
  value: string;
  icon: React.ReactNode;
  iconColor: string;
  badge?: React.ReactNode;
}

function SummaryCard({ title, value, icon, iconColor, badge }: SummaryCardProps) {
  return (
    <Card variant="elevated">
      <CardContent className="p-4">
        <div className="flex items-start justify-between">
          <div>
            <p className="text-xs text-slate-500 uppercase tracking-wider mb-1">{title}</p>
            <p className="text-xl font-bold text-slate-900">{value}</p>
          </div>
          <div className={cn('p-2 rounded-lg', iconColor)}>
            {icon}
          </div>
        </div>
        {badge && <div className="mt-3">{badge}</div>}
      </CardContent>
    </Card>
  );
}

interface InfoRowProps {
  label: string;
  value: string;
  icon: React.ReactNode;
}

function InfoRow({ label, value, icon }: InfoRowProps) {
  return (
    <div className="flex items-center gap-3 py-2 border-b border-slate-100 last:border-0">
      <div className={cn('p-2 rounded-lg bg-slate-100 text-slate-600')}>{icon}</div>
      <div className="flex-1 min-w-0">
        <p className="text-xs text-slate-500">{label}</p>
        <p className="text-sm font-medium text-slate-900 truncate">{value}</p>
      </div>
    </div>
  );
}

interface ActionRowProps {
  action: { action_type: string; actor_type: string; created_at: string; description: string };
}

function ActionRow({ action }: ActionRowProps) {
  return (
    <div className="flex items-center justify-between py-2 border-b border-slate-100 last:border-0">
      <div className="flex items-center gap-3">
        <div className="p-2 rounded-lg bg-slate-100">
          <FileText className="h-4 w-4 text-slate-600" />
        </div>
        <div>
          <p className="text-sm font-medium text-slate-900">{action.action_type.replace(/_/g, ' ')}</p>
          <p className="text-xs text-slate-500">{formatDateTime(action.created_at)}</p>
        </div>
      </div>
      <span className={cn('px-2 py-1 rounded-full text-xs font-medium', 'bg-emerald-100 text-emerald-700')}>
        {action.actor_type}
      </span>
    </div>
  );
}

interface NextActionCardProps {
  nextAction?: string;
  state: string;
}

function NextActionCard({ nextAction, state }: NextActionCardProps) {
  const actionMap: Record<string, { label: string; description: string; icon: React.ReactNode; color: string }> = {
    resubmit_document: { label: 'Kirim Ulang Dokumen', description: 'Minta pendaftar mengirim ulang dokumen yang bermasalah', icon: <FileText className="h-5 w-5" />, color: 'bg-blue-100 text-blue-600' },
    funding_guidance: { label: 'Panduan Funding', description: 'Bimbing pendaftar untuk melakukan transaksi pertama', icon: <CheckCircle className="h-5 w-5" />, color: 'bg-emerald-100 text-emerald-600' },
    human_review: { label: 'Review Manual', description: 'Kasus butuh keputusan staff', icon: <AlertCircle className="h-5 w-5" />, color: 'bg-amber-100 text-amber-600' },
    close_case: { label: 'Tutup Kasus', description: 'Kasus selesai atau ditutup', icon: <XCircle className="h-5 w-5" />, color: 'bg-slate-100 text-slate-600' },
    automatic_recovery: { label: 'Recovery Otomatis', description: 'Sistem akan melanjutkan recovery otomatis', icon: <CheckCircle className="h-5 w-5" />, color: 'bg-emerald-100 text-emerald-600' },
    needs_human_review: { label: 'Butuh Review Manual', description: 'Kasus butuh keputusan staff', icon: <AlertCircle className="h-5 w-5" />, color: 'bg-amber-100 text-amber-600' },
    request_human: { label: 'Minta Bantuan Staff', description: 'Staff perlu intervensi manual', icon: <AlertCircle className="h-5 w-5" />, color: 'bg-amber-100 text-amber-600' },
  };

  const key = nextAction || state;
  const action = actionMap[key] || { label: 'Tidak diketahui', description: '-', icon: <Clock className="h-5 w-5" />, color: 'bg-slate-100 text-slate-600' };

  return (
    <div className="flex items-center gap-3 p-3 rounded-lg border" style={{ backgroundColor: action.color.replace('text-', 'bg-').replace('600', '50'), borderColor: action.color.replace('text-', 'border-').replace('600', '200') }}>
      <div className={cn('p-2 rounded-lg', action.color.replace('text-', 'bg-').replace('600', '100'))}>
        {action.icon}
      </div>
      <div>
        <p className="font-medium text-slate-900">{action.label}</p>
        <p className="text-sm text-slate-500">{action.description}</p>
      </div>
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

function buildTimelineItems(recoveryCase: RecoveryCaseDetail) {
  return convertToTimelineItems(
    recoveryCase.funnel_events || [],
    recoveryCase.messages || [],
    recoveryCase.recovery_actions || [],
    recoveryCase.audit_logs || []
  );
}