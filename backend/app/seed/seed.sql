-- seed.sql
-- Seed data simulasi berdasarkan docs/API_DATABASE.md Bagian 5.
-- Idempotent (ON CONFLICT DO NOTHING) agar aman dijalankan ulang.

-- 1. Aktor internal demo
INSERT INTO users (id, name, email, role, status, created_at, updated_at) VALUES
('33333333-3333-3333-3333-333333333333', 'Sari CS KYC', 'sari.cs@example.test', 'cs_kyc_staff', 'active', NOW(), NOW()),
('44444444-4444-4444-4444-444444444444', 'Dewi Marketing', 'dewi.marketing@example.test', 'admin_marketing', 'active', NOW(), NOW())
ON CONFLICT (id) DO NOTHING;

-- 2. 100 user dummy pendaftar
INSERT INTO users (id, name, email, role, status, created_at, updated_at)
SELECT
    md5('user-' || n)::uuid,
    'Applicant ' || LPAD(n::text, 3, '0'),
    'applicant-' || LPAD(n::text, 3, '0') || '@example.test',
    'investment_user',
    'active',
    NOW(),
    NOW()
FROM generate_series(1, 100) AS s(n)
ON CONFLICT (id) DO NOTHING;

-- 3. 100 applicants mengikuti funnel brief
INSERT INTO applicants (
    id, user_id, external_ref, first_name, phone_masked,
    cohort_label, status, device_ref, is_simulation, created_at, updated_at
)
SELECT
    md5('applicant-' || n)::uuid,
    md5('user-' || n)::uuid,
    'APP-' || LPAD(n::text, 3, '0'),
    CASE
        WHEN n = 6 THEN 'Raka'
        WHEN n = 7 THEN 'Maya'
        WHEN n = 8 THEN 'Dito'
        ELSE 'Applicant ' || LPAD(n::text, 3, '0')
    END,
    '+62-8XX-XXX-' || LPAD(n::text, 3, '0'),
    'simulation',
    CASE
        WHEN n <= 3 THEN 'first_transaction_completed'
        WHEN n <= 5 THEN 'first_transaction_pending'
        WHEN n IN (6, 7) THEN 'kyc_rejected'
        WHEN n = 8 THEN 'kyc_stuck'
        WHEN n = 9 THEN 'kyc_started'
        WHEN n <= 42 THEN 'homepage_viewed'
        ELSE 'installed'
    END,
    CASE WHEN n = 8 THEN 'SIM-SHARED-DEVICE-01' ELSE 'SIM-DEVICE-' || LPAD(n::text, 3, '0') END,
    TRUE,
    NOW(),
    NOW()
FROM generate_series(1, 100) AS s(n)
ON CONFLICT (id) DO NOTHING;

-- 4. Funnel events: 100 -> 42 -> 9 -> 7 -> 5 -> 3
INSERT INTO funnel_events (
    id, applicant_id, event_name, event_at, source,
    metadata, cohort_label, idempotency_key, is_simulation
)
SELECT
    md5('event-install-' || n)::uuid,
    md5('applicant-' || n)::uuid,
    'install',
    '2026-01-01T08:00:00+07:00'::timestamptz + (n * INTERVAL '1 minute'),
    'seed',
    '{}'::jsonb,
    'simulation',
    'seed-install-' || n,
    TRUE
FROM generate_series(1, 100) AS s(n)
ON CONFLICT (idempotency_key) DO NOTHING;

INSERT INTO funnel_events (
    id, applicant_id, event_name, event_at, source,
    metadata, cohort_label, idempotency_key, is_simulation
)
SELECT
    md5('event-homepage-' || n)::uuid,
    md5('applicant-' || n)::uuid,
    'homepage_viewed',
    '2026-01-01T09:00:00+07:00'::timestamptz + (n * INTERVAL '2 minute'),
    'seed', '{}'::jsonb, 'simulation', 'seed-homepage-' || n, TRUE
FROM generate_series(1, 42) AS s(n)
ON CONFLICT (idempotency_key) DO NOTHING;

INSERT INTO funnel_events (
    id, applicant_id, event_name, event_at, source,
    metadata, cohort_label, idempotency_key, is_simulation
)
SELECT
    md5('event-kyc-started-' || n)::uuid,
    md5('applicant-' || n)::uuid,
    'kyc_started',
    '2026-01-02T09:00:00+07:00'::timestamptz + (n * INTERVAL '3 minute'),
    'seed', '{}'::jsonb, 'simulation', 'seed-kyc-started-' || n, TRUE
FROM generate_series(1, 9) AS s(n)
ON CONFLICT (idempotency_key) DO NOTHING;

INSERT INTO funnel_events (
    id, applicant_id, event_name, event_at, source,
    metadata, cohort_label, idempotency_key, is_simulation
)
SELECT
    md5('event-kyc-completed-' || n)::uuid,
    md5('applicant-' || n)::uuid,
    'kyc_completed',
    '2026-01-02T10:00:00+07:00'::timestamptz + (n * INTERVAL '4 minute'),
    'seed', '{}'::jsonb, 'simulation', 'seed-kyc-completed-' || n, TRUE
FROM generate_series(1, 7) AS s(n)
ON CONFLICT (idempotency_key) DO NOTHING;

INSERT INTO funnel_events (
    id, applicant_id, event_name, event_at, source,
    metadata, cohort_label, idempotency_key, is_simulation
)
SELECT
    md5('event-kyc-approved-' || n)::uuid,
    md5('applicant-' || n)::uuid,
    'kyc_approved',
    '2026-01-02T11:00:00+07:00'::timestamptz + (n * INTERVAL '5 minute'),
    'seed', '{}'::jsonb, 'simulation', 'seed-kyc-approved-' || n, TRUE
FROM generate_series(1, 5) AS s(n)
ON CONFLICT (idempotency_key) DO NOTHING;

INSERT INTO funnel_events (
    id, applicant_id, event_name, event_at, source,
    metadata, cohort_label, idempotency_key, is_simulation
)
SELECT
    md5('event-first-tx-' || n)::uuid,
    md5('applicant-' || n)::uuid,
    'first_transaction_completed',
    '2026-01-03T11:00:00+07:00'::timestamptz + (n * INTERVAL '5 minute'),
    'seed', '{}'::jsonb, 'simulation', 'seed-first-tx-' || n, TRUE
FROM generate_series(1, 3) AS s(n)
ON CONFLICT (idempotency_key) DO NOTHING;

-- Dua applicant ditolak karena alasan yang dapat diperbaiki (APP-006 dan APP-007)
INSERT INTO funnel_events (
    id, applicant_id, event_name, event_at, source,
    metadata, cohort_label, idempotency_key, is_simulation
) VALUES
(
    md5('event-rejected-6')::uuid, md5('applicant-6')::uuid,
    'kyc_rejected', '2026-01-02T12:00:00+07:00', 'seed',
    '{"reason_code":"KTP_BLURRY"}'::jsonb, 'simulation', 'seed-rejected-6', TRUE
),
(
    md5('event-rejected-7')::uuid, md5('applicant-7')::uuid,
    'kyc_rejected', '2026-01-02T12:05:00+07:00', 'seed',
    '{"reason_code":"NPWP_MISMATCH"}'::jsonb, 'simulation', 'seed-rejected-7', TRUE
)
ON CONFLICT (idempotency_key) DO NOTHING;

-- APP-006 pulih pada hasil demo: event recovery_started, kyc_resubmitted, dan kyc_approved
INSERT INTO funnel_events (
    id, applicant_id, event_name, event_at, source,
    metadata, cohort_label, idempotency_key, is_simulation
) VALUES
(
    md5('event-recovery-started-6')::uuid, md5('applicant-6')::uuid,
    'recovery_started', '2026-01-02T12:01:00+07:00', 'seed',
    '{"reason_code":"KTP_BLURRY"}'::jsonb, 'simulation', 'seed-recovery-started-6', TRUE
),
(
    md5('event-kyc-resubmitted-6')::uuid, md5('applicant-6')::uuid,
    'kyc_resubmitted', '2026-01-02T12:30:00+07:00', 'seed',
    '{"attempt_no":2}'::jsonb, 'simulation', 'seed-kyc-resubmitted-6', TRUE
),
(
    md5('event-kyc-approved-recovery-6')::uuid, md5('applicant-6')::uuid,
    'kyc_approved', '2026-01-02T12:35:00+07:00', 'seed',
    '{"source":"recovery_validation"}'::jsonb, 'simulation', 'seed-kyc-approved-recovery-6', TRUE
)
ON CONFLICT (idempotency_key) DO NOTHING;

-- APP-008 indikasi FraudShield
INSERT INTO funnel_events (
    id, applicant_id, event_name, event_at, source,
    metadata, cohort_label, idempotency_key, is_simulation
) VALUES
(
    md5('event-rejected-8')::uuid, md5('applicant-8')::uuid,
    'kyc_rejected', '2026-01-02T12:10:00+07:00', 'seed',
    '{"fraud_trigger_code":"IDENTITY_FIELDS_INCONSISTENT"}'::jsonb, 'simulation', 'seed-rejected-8', TRUE
),
(
    md5('event-review-8')::uuid, md5('applicant-8')::uuid,
    'human_review_started', '2026-01-02T12:11:00+07:00', 'seed',
    '{"priority":"P1"}'::jsonb, 'simulation', 'seed-review-8', TRUE
)
ON CONFLICT (idempotency_key) DO NOTHING;

-- 5. KYC Submissions
INSERT INTO kyc_submissions (
    id, applicant_id, attempt_no, status, reason_code,
    document_type, file_ref, validation_summary,
    submitted_at, validated_at, is_simulation, created_at
) VALUES
(
    md5('kyc-submission-6')::uuid, md5('applicant-6')::uuid, 1,
    'rejected', 'KTP_BLURRY', 'ktp', 'dummy/APP-006/ktp-blurry.jpg',
    '{"document_quality":"blurry"}'::jsonb,
    '2026-01-02T11:50:00+07:00', '2026-01-02T12:00:00+07:00', TRUE, NOW()
),
(
    md5('kyc-submission-7')::uuid, md5('applicant-7')::uuid, 1,
    'rejected', 'NPWP_MISMATCH', 'npwp', 'dummy/APP-007/npwp-ref.jpg',
    '{"identity_consistency":"mismatch"}'::jsonb,
    '2026-01-02T11:55:00+07:00', '2026-01-02T12:05:00+07:00', TRUE, NOW()
),
(
    md5('kyc-submission-8')::uuid, md5('applicant-8')::uuid, 1,
    'needs_review', 'KYC_STUCK', 'combined', 'dummy/APP-008/combined-ref',
    '{"identity_fields":"conflict","resubmission_failures":2}'::jsonb,
    '2026-01-02T12:00:00+07:00', '2026-01-02T12:10:00+07:00', TRUE, NOW()
),
(
    md5('kyc-submission-5')::uuid, md5('applicant-5')::uuid, 1,
    'approved', 'APPROVED_NO_FUNDING', 'combined', 'dummy/APP-005/kyc-approved',
    '{}'::jsonb,
    '2026-01-03T09:50:00+07:00', '2026-01-03T10:00:00+07:00', TRUE, NOW()
)
ON CONFLICT (id) DO NOTHING;

-- 6. Recovery Cases (CASE-005, CASE-006, CASE-007, CASE-008)
INSERT INTO recovery_cases (
    id, case_ref, applicant_id, kyc_submission_id, reason_code, state,
    priority, next_action, recovery_score, fraud_risk,
    retry_count, opened_at, is_simulation
) VALUES
(
    md5('recovery-case-6')::uuid, 'CASE-006', md5('applicant-6')::uuid,
    md5('kyc-submission-6')::uuid, 'KTP_BLURRY', 'guided_resubmission',
    'P2', 'resubmit_document', 84, 'low', 0, '2026-01-02T12:01:00+07:00', TRUE
),
(
    md5('recovery-case-7')::uuid, 'CASE-007', md5('applicant-7')::uuid,
    md5('kyc-submission-7')::uuid, 'NPWP_MISMATCH', 'human_review',
    'P1', 'needs_human_review', 55, 'medium', 0, '2026-01-02T12:11:00+07:00', TRUE
),
(
    md5('recovery-case-8')::uuid, 'CASE-008', md5('applicant-8')::uuid,
    md5('kyc-submission-8')::uuid, 'KYC_STUCK', 'human_review',
    'P1', 'needs_human_review', 20, 'high', 0, '2026-01-02T12:11:00+07:00', TRUE
),
(
    md5('recovery-case-5')::uuid, 'CASE-005', md5('applicant-5')::uuid,
    md5('kyc-submission-5')::uuid, 'APPROVED_NO_FUNDING', 'funding_guidance',
    'P3', 'funding_guidance', NULL, 'low', 0, '2026-01-03T10:00:00+07:00', TRUE
)
ON CONFLICT (id) DO NOTHING;

-- 7. Consents
INSERT INTO consents (
    id, applicant_id, consent_type, status, source, recorded_at, metadata, is_simulation
) VALUES
(
    md5('consent-6')::uuid, md5('applicant-6')::uuid,
    'recovery_message', 'opt_in', 'seed', NOW(), '{}'::jsonb, TRUE
),
(
    md5('consent-7')::uuid, md5('applicant-7')::uuid,
    'recovery_message', 'opt_in', 'seed', NOW(), '{}'::jsonb, TRUE
),
(
    md5('consent-8')::uuid, md5('applicant-8')::uuid,
    'recovery_message', 'opt_in', 'seed', NOW(), '{}'::jsonb, TRUE
),
(
    md5('consent-5')::uuid, md5('applicant-5')::uuid,
    'recovery_message', 'opt_in', 'seed', NOW(), '{}'::jsonb, TRUE
)
ON CONFLICT (applicant_id, consent_type) DO NOTHING;

-- 8. Fraud Checks
INSERT INTO fraud_checks (
    id, applicant_id, recovery_case_id, kyc_submission_id,
    classification, fraud_trigger_code, fraud_risk, next_action, signals, rule_version,
    model_name, model_version, feature_version, checked_at, is_simulation
) VALUES
(
    md5('fraud-check-6')::uuid, md5('applicant-6')::uuid,
    md5('recovery-case-6')::uuid, md5('kyc-submission-6')::uuid,
    'correctable_data_issue', NULL, 'low', 'automatic_recovery', '[]'::jsonb, 'demo-rules-1',
    'isolation_forest_simulation', 'demo-1', 'features-1', NOW(), TRUE
),
(
    md5('fraud-check-7')::uuid, md5('applicant-7')::uuid,
    md5('recovery-case-7')::uuid, md5('kyc-submission-7')::uuid,
    'needs_more_information', 'DOCUMENT_FIELDS_CHANGE_REPEATEDLY', 'medium', 'needs_human_review',
    '["DOCUMENT_FIELDS_CHANGE_REPEATEDLY"]'::jsonb, 'demo-rules-1',
    'isolation_forest_simulation', 'demo-1', 'features-1', NOW(), TRUE
),
(
    md5('fraud-check-8')::uuid, md5('applicant-8')::uuid,
    md5('recovery-case-8')::uuid, md5('kyc-submission-8')::uuid,
    'possible_identity_fraud_indicator', 'IDENTITY_FIELDS_INCONSISTENT', 'high', 'needs_human_review',
    '["IDENTITY_FIELDS_INCONSISTENT","MANY_APPLICANTS_ONE_DEVICE","REPEATED_RESUBMISSION_FAILURE"]'::jsonb,
    'demo-rules-1', 'isolation_forest_simulation', 'demo-1', 'features-1', NOW(), TRUE
)
ON CONFLICT (id) DO NOTHING;

-- 9. WhatsApp Conversations
INSERT INTO whatsapp_conversations (
    id, applicant_id, recovery_case_id, channel, status, started_at, is_simulation
) VALUES
(
    md5('conversation-6')::uuid, md5('applicant-6')::uuid,
    md5('recovery-case-6')::uuid, 'whatsapp_simulator', 'open', '2026-01-02T12:01:00+07:00', TRUE
),
(
    md5('conversation-8')::uuid, md5('applicant-8')::uuid,
    md5('recovery-case-8')::uuid, 'whatsapp_simulator', 'paused', '2026-01-02T12:11:00+07:00', TRUE
),
(
    md5('conversation-5')::uuid, md5('applicant-5')::uuid,
    md5('recovery-case-5')::uuid, 'whatsapp_simulator', 'open', '2026-01-03T10:00:00+07:00', TRUE
)
ON CONFLICT (id) DO NOTHING;

-- 10. WhatsApp Messages
INSERT INTO whatsapp_messages (
    id, conversation_id, applicant_id, direction, sender_type,
    message_type, content, action_key, template_key,
    delivery_status, sent_at, idempotency_key, is_simulation
) VALUES
(
    md5('message-6-1')::uuid, md5('conversation-6')::uuid,
    md5('applicant-6')::uuid, 'outbound', 'agent', 'text',
    'Foto KTP kamu belum cukup jelas. Silakan unggah ulang melalui halaman resmi SIMinvest.',
    'resubmit_document', 'KTP_BLURRY_GUIDANCE', 'simulated', '2026-01-02T12:01:00+07:00', 'seed-message-6-1', TRUE
),
(
    md5('message-8-1')::uuid, md5('conversation-8')::uuid,
    md5('applicant-8')::uuid, 'outbound', 'agent', 'text',
    'Kami perlu meninjau kembali data KYC kamu sebelum proses dapat dilanjutkan.',
    'request_human', 'NEUTRAL_HUMAN_REVIEW', 'simulated', '2026-01-02T12:11:00+07:00', 'seed-message-8-1', TRUE
),
(
    md5('message-5-1')::uuid, md5('conversation-5')::uuid,
    md5('applicant-5')::uuid, 'outbound', 'agent', 'text',
    'KYC kamu sudah disetujui pada simulasi ini. Kami dapat memandu langkah pendanaan pertama melalui alur resmi SIMinvest.',
    'funding_guidance', 'APPROVED_NO_FUNDING_GUIDANCE', 'simulated', '2026-01-03T10:00:00+07:00', 'seed-message-5-1', TRUE
)
ON CONFLICT (idempotency_key) DO NOTHING;
