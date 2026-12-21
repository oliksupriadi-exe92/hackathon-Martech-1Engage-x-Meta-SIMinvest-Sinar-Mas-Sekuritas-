-- 001_initial_schema.sql
-- Skema PostgreSQL kanonik berdasarkan docs/API_DATABASE.md
-- Urutan migrasi: users -> applicants -> kyc_submissions -> funnel_events ->
-- recovery_cases -> whatsapp_conversations -> whatsapp_messages -> consents ->
-- fraud_checks -> recovery_actions -> audit_logs

CREATE TABLE IF NOT EXISTS users (
    id UUID PRIMARY KEY,
    name VARCHAR(120) NOT NULL,
    email VARCHAR(255) UNIQUE NOT NULL,
    role VARCHAR(32) NOT NULL CHECK (
        role IN ('investment_user', 'cs_kyc_staff', 'admin_marketing')
    ),
    status VARCHAR(16) NOT NULL DEFAULT 'active' CHECK (
        status IN ('active', 'inactive')
    ),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS applicants (
    id UUID PRIMARY KEY,
    user_id UUID UNIQUE REFERENCES users(id) ON DELETE SET NULL,
    external_ref VARCHAR(64) UNIQUE NOT NULL,
    first_name VARCHAR(80) NOT NULL,
    phone_masked VARCHAR(32),
    cohort_label VARCHAR(32) NOT NULL DEFAULT 'simulation',
    status VARCHAR(40) NOT NULL CHECK (status IN (
        'installed',
        'homepage_viewed',
        'kyc_started',
        'kyc_stuck',
        'kyc_rejected',
        'kyc_approved',
        'funding_started',
        'first_transaction_pending',
        'first_transaction_completed',
        'resolved',
        'opted_out'
    )),
    device_ref VARCHAR(80),
    is_simulation BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_applicants_status ON applicants(status);
CREATE INDEX IF NOT EXISTS idx_applicants_cohort ON applicants(cohort_label);

CREATE TABLE IF NOT EXISTS kyc_submissions (
    id UUID PRIMARY KEY,
    applicant_id UUID NOT NULL REFERENCES applicants(id) ON DELETE CASCADE,
    attempt_no INTEGER NOT NULL CHECK (attempt_no >= 1),
    status VARCHAR(24) NOT NULL CHECK (status IN (
        'started', 'submitted', 'approved', 'rejected', 'needs_review'
    )),
    reason_code VARCHAR(48) CHECK (reason_code IS NULL OR reason_code IN (
        'KTP_BLURRY', 'SELFIE_BLURRY', 'NPWP_MISMATCH',
        'BANK_INFO_MISMATCH', 'KYC_STUCK',
        'APPROVED_NO_FUNDING', 'FUNDED_NO_FIRST_TRANSACTION'
    )),
    document_type VARCHAR(24) CHECK (
        document_type IN ('ktp', 'selfie', 'npwp', 'bank_info', 'combined')
    ),
    file_ref VARCHAR(255),
    validation_summary JSONB NOT NULL DEFAULT '{}'::jsonb,
    submitted_at TIMESTAMPTZ,
    validated_at TIMESTAMPTZ,
    is_simulation BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (applicant_id, attempt_no)
);

CREATE INDEX IF NOT EXISTS idx_kyc_submissions_applicant
    ON kyc_submissions(applicant_id, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_kyc_submissions_reason
    ON kyc_submissions(reason_code);

CREATE TABLE IF NOT EXISTS funnel_events (
    id UUID PRIMARY KEY,
    applicant_id UUID NOT NULL REFERENCES applicants(id) ON DELETE CASCADE,
    event_name VARCHAR(48) NOT NULL CHECK (event_name IN (
        'install',
        'homepage_viewed',
        'kyc_started',
        'kyc_step_completed',
        'kyc_completed',
        'kyc_rejected',
        'kyc_resubmitted',
        'kyc_approved',
        'recovery_started',
        'funding_started',
        'funding_completed',
        'first_transaction_pending',
        'first_transaction_completed',
        'human_review_started',
        'recovery_resolved',
        'opted_out'
    )),
    event_at TIMESTAMPTZ NOT NULL,
    source VARCHAR(48) NOT NULL CHECK (source IN (
        'seed', 'simulator', 'api', 'staff'
    )),
    metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
    cohort_label VARCHAR(32) NOT NULL DEFAULT 'simulation',
    idempotency_key VARCHAR(120) UNIQUE NOT NULL,
    is_simulation BOOLEAN NOT NULL DEFAULT TRUE
);

CREATE INDEX IF NOT EXISTS idx_funnel_events_name_time
    ON funnel_events(event_name, event_at);
CREATE INDEX IF NOT EXISTS idx_funnel_events_applicant_time
    ON funnel_events(applicant_id, event_at);

CREATE TABLE IF NOT EXISTS recovery_cases (
    id UUID PRIMARY KEY,
    case_ref VARCHAR(32) UNIQUE NOT NULL CHECK (case_ref ~ '^CASE-[0-9]{3,}$'),
    applicant_id UUID NOT NULL REFERENCES applicants(id) ON DELETE CASCADE,
    kyc_submission_id UUID REFERENCES kyc_submissions(id) ON DELETE SET NULL,
    reason_code VARCHAR(48) NOT NULL CHECK (reason_code IN (
        'KTP_BLURRY', 'SELFIE_BLURRY', 'NPWP_MISMATCH',
        'BANK_INFO_MISMATCH', 'KYC_STUCK',
        'APPROVED_NO_FUNDING', 'FUNDED_NO_FIRST_TRANSACTION'
    )),
    state VARCHAR(40) NOT NULL CHECK (state IN (
        'detected',
        'agent_contacted',
        'guided_resubmission',
        'awaiting_resubmission',
        'revalidation_pending',
        'funding_guidance',
        'first_transaction_pending',
        'human_review',
        'resolved',
        'opted_out'
    )),
    priority VARCHAR(8) NOT NULL DEFAULT 'P3' CHECK (
        priority IN ('P0', 'P1', 'P2', 'P3')
    ),
    next_action VARCHAR(64) CHECK (next_action IS NULL OR next_action IN (
        'resubmit_document', 'funding_guidance',
        'first_transaction_guidance', 'needs_human_review',
        'request_human', 'opt_out', 'validate_resubmission'
    )),
    recovery_score SMALLINT CHECK (recovery_score BETWEEN 0 AND 100),
    fraud_risk VARCHAR(8) CHECK (fraud_risk IN ('low', 'medium', 'high')),
    assigned_to_user_id UUID REFERENCES users(id) ON DELETE SET NULL,
    retry_count INTEGER NOT NULL DEFAULT 0 CHECK (retry_count >= 0),
    opened_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    resolved_at TIMESTAMPTZ,
    is_simulation BOOLEAN NOT NULL DEFAULT TRUE
);

CREATE INDEX IF NOT EXISTS idx_recovery_cases_queue
    ON recovery_cases(state, priority, opened_at);
CREATE INDEX IF NOT EXISTS idx_recovery_cases_applicant
    ON recovery_cases(applicant_id, opened_at DESC);

CREATE TABLE IF NOT EXISTS whatsapp_conversations (
    id UUID PRIMARY KEY,
    applicant_id UUID NOT NULL REFERENCES applicants(id) ON DELETE CASCADE,
    recovery_case_id UUID REFERENCES recovery_cases(id) ON DELETE SET NULL,
    channel VARCHAR(32) NOT NULL DEFAULT 'whatsapp_simulator' CHECK (
        channel IN ('whatsapp_simulator', 'whatsapp_business_assumption')
    ),
    status VARCHAR(16) NOT NULL DEFAULT 'open' CHECK (
        status IN ('open', 'paused', 'closed', 'opted_out')
    ),
    started_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    closed_at TIMESTAMPTZ,
    is_simulation BOOLEAN NOT NULL DEFAULT TRUE
);

CREATE INDEX IF NOT EXISTS idx_conversations_applicant
    ON whatsapp_conversations(applicant_id, started_at DESC);

CREATE TABLE IF NOT EXISTS whatsapp_messages (
    id UUID PRIMARY KEY,
    conversation_id UUID NOT NULL REFERENCES whatsapp_conversations(id) ON DELETE CASCADE,
    applicant_id UUID NOT NULL REFERENCES applicants(id) ON DELETE CASCADE,
    direction VARCHAR(8) NOT NULL CHECK (direction IN ('inbound', 'outbound')),
    sender_type VARCHAR(16) NOT NULL CHECK (
        sender_type IN ('applicant', 'agent', 'staff', 'system')
    ),
    message_type VARCHAR(24) NOT NULL CHECK (
        message_type IN ('text', 'button', 'document_ref', 'system_event')
    ),
    content TEXT NOT NULL,
    action_key VARCHAR(48),
    template_key VARCHAR(64),
    delivery_status VARCHAR(16) NOT NULL DEFAULT 'simulated' CHECK (
        delivery_status IN ('queued', 'sent', 'delivered', 'failed', 'simulated')
    ),
    idempotency_key VARCHAR(120) UNIQUE,
    sent_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    is_simulation BOOLEAN NOT NULL DEFAULT TRUE
);

CREATE INDEX IF NOT EXISTS idx_messages_conversation_time
    ON whatsapp_messages(conversation_id, sent_at);

CREATE TABLE IF NOT EXISTS consents (
    id UUID PRIMARY KEY,
    applicant_id UUID NOT NULL REFERENCES applicants(id) ON DELETE CASCADE,
    consent_type VARCHAR(32) NOT NULL CHECK (
        consent_type IN ('recovery_message', 'whatsapp_contact', 'data_processing_simulation')
    ),
    status VARCHAR(16) NOT NULL CHECK (
        status IN ('opt_in', 'opt_out', 'unknown')
    ),
    source VARCHAR(32) NOT NULL CHECK (
        source IN ('simulator', 'seed', 'staff', 'api')
    ),
    recorded_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
    is_simulation BOOLEAN NOT NULL DEFAULT TRUE,
    UNIQUE (applicant_id, consent_type)
);

CREATE TABLE IF NOT EXISTS fraud_checks (
    id UUID PRIMARY KEY,
    applicant_id UUID NOT NULL REFERENCES applicants(id) ON DELETE CASCADE,
    recovery_case_id UUID REFERENCES recovery_cases(id) ON DELETE SET NULL,
    kyc_submission_id UUID REFERENCES kyc_submissions(id) ON DELETE SET NULL,
    classification VARCHAR(48) NOT NULL CHECK (classification IN (
        'correctable_data_issue',
        'possible_identity_fraud_indicator',
        'needs_more_information'
    )),
    fraud_trigger_code VARCHAR(64) CHECK (fraud_trigger_code IS NULL OR fraud_trigger_code IN (
        'IDENTITY_FIELDS_INCONSISTENT',
        'MANY_APPLICANTS_ONE_DEVICE',
        'REPEATED_RESUBMISSION_FAILURE',
        'DOCUMENT_FIELDS_CHANGE_REPEATEDLY',
        'KYC_RESULT_CONFLICT',
        'UNUSUAL_RECOVERY_PATTERN'
    )),
    fraud_risk VARCHAR(8) NOT NULL CHECK (fraud_risk IN ('low', 'medium', 'high')),
    next_action VARCHAR(64) NOT NULL CHECK (next_action IN (
        'automatic_recovery', 'needs_human_review', 'request_human'
    )),
    signals JSONB NOT NULL DEFAULT '[]'::jsonb,
    rule_version VARCHAR(32) NOT NULL,
    model_name VARCHAR(80),
    model_version VARCHAR(32),
    feature_version VARCHAR(32),
    checked_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    is_simulation BOOLEAN NOT NULL DEFAULT TRUE
);

CREATE INDEX IF NOT EXISTS idx_fraud_checks_applicant_time
    ON fraud_checks(applicant_id, checked_at DESC);
CREATE INDEX IF NOT EXISTS idx_fraud_checks_risk
    ON fraud_checks(fraud_risk, checked_at DESC);

CREATE TABLE IF NOT EXISTS recovery_actions (
    id UUID PRIMARY KEY,
    recovery_case_id UUID NOT NULL REFERENCES recovery_cases(id) ON DELETE CASCADE,
    actor_user_id UUID REFERENCES users(id) ON DELETE SET NULL,
    action_type VARCHAR(48) NOT NULL CHECK (action_type IN (
        'start_recovery',
        'send_agent_message',
        'request_resubmission',
        'validate_resubmission',
        'take_over',
        'request_more_information',
        'resolve_case',
        'opt_out'
    )),
    from_state VARCHAR(40),
    to_state VARCHAR(40),
    note TEXT,
    metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    is_simulation BOOLEAN NOT NULL DEFAULT TRUE
);

CREATE INDEX IF NOT EXISTS idx_recovery_actions_case_time
    ON recovery_actions(recovery_case_id, created_at);

CREATE TABLE IF NOT EXISTS audit_logs (
    id UUID PRIMARY KEY,
    actor_user_id UUID REFERENCES users(id) ON DELETE SET NULL,
    applicant_id UUID REFERENCES applicants(id) ON DELETE SET NULL,
    recovery_case_id UUID REFERENCES recovery_cases(id) ON DELETE SET NULL,
    action VARCHAR(64) NOT NULL,
    from_state VARCHAR(40),
    to_state VARCHAR(40),
    metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    is_simulation BOOLEAN NOT NULL DEFAULT TRUE
);

CREATE INDEX IF NOT EXISTS idx_audit_logs_case_time
    ON audit_logs(recovery_case_id, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_audit_logs_applicant_time
    ON audit_logs(applicant_id, created_at DESC);
