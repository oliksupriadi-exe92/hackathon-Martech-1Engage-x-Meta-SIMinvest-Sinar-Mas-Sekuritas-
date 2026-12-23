"""Message frequency guardrails untuk recovery messages (DETECTION.md 6.4).

Batas simulasi untuk mencegah spam pada demo:
- Maksimal 1 pesan recovery awal per case
- Maksimal 1 pengingat setelah tidak merespons
- Maksimal 3 pesan otomatis per case sebelum review staf
- Hentikan pesan otomatis setelah opt-out, request human, atau status resolved
- Jangan kirim ulang jika idempotency key sudah tercatat
"""

from sqlalchemy.orm import Session
from sqlalchemy import func

from app.db.models import WhatsAppMessage, RecoveryCase, Consent
from app.schemas.recovery import RecoveryState


class MessageGuard:
    """Guardrails untuk frekuensi dan izin kirim pesan."""

    MAX_INITIAL_MESSAGES = 1
    MAX_REMINDERS = 1
    MAX_AUTO_MESSAGES_BEFORE_STAFF = 3

    def __init__(self, db: Session):
        self.db = db

    def check_consent(self, applicant_id: str) -> tuple[bool, str]:
        """
        Cek status consent untuk recovery_message.
        Returns: (allowed, reason)
        """
        consent = self.db.query(Consent).filter(
            Consent.applicant_id == applicant_id,
            Consent.consent_type == "recovery_message"
        ).first()

        if not consent:
            return False, "consent_not_found"

        if consent.status == "opt_out":
            return False, "opted_out"

        if consent.status != "opt_in":
            return False, f"consent_status_{consent.status}"

        return True, "ok"

    def check_case_state_allows_messages(self, case: RecoveryCase) -> tuple[bool, str]:
        """
        Cek apakah state case mengizinkan pesan otomatis.
        Returns: (allowed, reason)
        """
        # State yang menghentikan pesan otomatis
        blocked_states = {
            RecoveryState.OPTED_OUT.value: "opted_out",
            RecoveryState.RESOLVED.value: "resolved",
            RecoveryState.HUMAN_REVIEW.value: "human_review",
        }

        if case.state in blocked_states:
            return False, blocked_states[case.state]

        return True, "ok"

    def count_agent_messages(self, conversation_id: str) -> int:
        """Hitung jumlah pesan outbound dari agent untuk conversation ini."""
        return self.db.query(func.count(WhatsAppMessage.id)).filter(
            WhatsAppMessage.conversation_id == conversation_id,
            WhatsAppMessage.direction == "outbound",
            WhatsAppMessage.sender_type == "agent",
        ).scalar() or 0

    def count_total_auto_messages(self, case_id: str) -> int:
        """Hitung total pesan otomatis (agent + system) untuk case ini."""
        # Get conversation for this case
        from app.db.models import WhatsAppConversation
        conversation = self.db.query(WhatsAppConversation).filter(
            WhatsAppConversation.recovery_case_id == case_id
        ).first()

        if not conversation:
            return 0

        return self.db.query(func.count(WhatsAppMessage.id)).filter(
            WhatsAppMessage.conversation_id == conversation.id,
            WhatsAppMessage.direction == "outbound",
            WhatsAppMessage.sender_type.in_(["agent", "system"]),
        ).scalar() or 0

    def can_send_initial_message(self, case: RecoveryCase, conversation_id: str) -> tuple[bool, str]:
        """
        Cek apakah bisa kirim pesan recovery awal.
        Hanya 1 pesan awal per case.
        """
        agent_msg_count = self.count_agent_messages(conversation_id)
        if agent_msg_count >= self.MAX_INITIAL_MESSAGES:
            return False, "max_initial_messages_reached"
        return True, "ok"

    def can_send_reminder(self, case: RecoveryCase, conversation_id: str) -> tuple[bool, str]:
        """
        Cek apakah bisa kirim pengingat.
        Maksimal 1 pengingat setelah tidak merespons.
        """
        total_auto = self.count_total_auto_messages(str(case.id))
        # Initial message + 1 reminder = 2
        if total_auto >= self.MAX_INITIAL_MESSAGES + self.MAX_REMINDERS:
            return False, "max_reminders_reached"
        return True, "ok"

    def can_send_auto_message(self, case: RecoveryCase, conversation_id: str) -> tuple[bool, str]:
        """
        Cek apakah bisa kirim pesan otomatis (agent/system).
        Maksimal 3 pesan sebelum review staf.
        """
        total_auto = self.count_total_auto_messages(str(case.id))
        if total_auto >= self.MAX_AUTO_MESSAGES_BEFORE_STAFF:
            return False, "max_auto_messages_reached"
        return True, "ok"

    def check_idempotency(self, idempotency_key: str) -> tuple[bool, str]:
        """
        Cek apakah idempotency_key sudah digunakan.
        Returns: (allowed, reason) - allowed=False jika sudah ada
        """
        existing = self.db.query(WhatsAppMessage).filter(
            WhatsAppMessage.idempotency_key == idempotency_key
        ).first()

        if existing:
            return False, "duplicate_idempotency_key"

        return True, "ok"

    def check_all_guards(
        self,
        case: RecoveryCase,
        conversation_id: str,
        applicant_id: str,
        idempotency_key: str,
        is_reminder: bool = False,
    ) -> tuple[bool, str]:
        """
        Jalankan semua guardrails.
        Returns: (allowed, reason)
        """
        # 1. Consent check
        allowed, reason = self.check_consent(applicant_id)
        if not allowed:
            return False, f"consent:{reason}"

        # 2. Case state check
        allowed, reason = self.check_case_state_allows_messages(case)
        if not allowed:
            return False, f"case_state:{reason}"

        # 3. Idempotency check
        allowed, reason = self.check_idempotency(idempotency_key)
        if not allowed:
            return False, f"idempotency:{reason}"

        # 4. Frequency check
        if is_reminder:
            allowed, reason = self.can_send_reminder(case, conversation_id)
        else:
            # Untuk pesan awal, cek initial message limit
            agent_count = self.count_agent_messages(conversation_id)
            if agent_count == 0:
                allowed, reason = self.can_send_initial_message(case, conversation_id)
            else:
                allowed, reason = self.can_send_auto_message(case, conversation_id)

        if not allowed:
            return False, f"frequency:{reason}"

        return True, "ok"


def get_message_guard(db: Session) -> MessageGuard:
    """Factory untuk MessageGuard."""
    return MessageGuard(db)
