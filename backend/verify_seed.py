from app.db.session import SessionLocal
from sqlalchemy import text

db = SessionLocal()
try:
    result = db.execute(text("""
        SELECT event_name, COUNT(DISTINCT applicant_id) AS applicant_count
        FROM funnel_events
        WHERE cohort_label = 'simulation'
        GROUP BY event_name
        ORDER BY applicant_count DESC
    """)).fetchall()
    for row in result:
        print(f'{row.event_name}: {row.applicant_count}')

    # Also check applicants table
    result2 = db.execute(text("""
        SELECT status, COUNT(*) as count
        FROM applicants
        WHERE cohort_label = 'simulation'
        GROUP BY status
        ORDER BY count DESC
    """)).fetchall()
    print("\nApplicants by status:")
    for row in result2:
        print(f'{row.status}: {row.count}')

    # Check recovery_cases
    result3 = db.execute(text("""
        SELECT case_ref, reason_code, state, priority, recovery_score, fraud_risk
        FROM recovery_cases
        WHERE is_simulation = TRUE
        ORDER BY case_ref
    """)).fetchall()
    print("\nRecovery cases:")
    for row in result3:
        print(f'{row.case_ref} | {row.reason_code} | {row.state} | {row.priority} | score={row.recovery_score} | risk={row.fraud_risk}')

    # Check fraud_checks
    result4 = db.execute(text("""
        SELECT applicant_id, classification, fraud_trigger_code, fraud_risk, next_action, signals
        FROM fraud_checks
        WHERE is_simulation = TRUE
        ORDER BY applicant_id
    """)).fetchall()
    print("\nFraud checks:")
    for row in result4:
        print(f'{row.applicant_id} | {row.classification} | {row.fraud_trigger_code} | {row.fraud_risk} | {row.next_action} | {row.signals}')

finally:
    db.close()