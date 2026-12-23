"""Skema Pydantic untuk WhatsApp Simulator messages dan webhook payload."""
from datetime import datetime
from enum import Enum
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class SimulationBase(BaseModel):
    model_config = ConfigDict(extra="forbid")
    is_simulation: bool = True


class MessageDirection(str, Enum):
    INBOUND = "inbound"
    OUTBOUND = "outbound"


class MessageSenderType(str, Enum):
    APPLICANT = "applicant"
    AGENT = "agent"
    STAFF = "staff"
    SYSTEM = "system"


class MessageType(str, Enum):
    TEXT = "text"
    BUTTON = "button"
    DOCUMENT_REF = "document_ref"
    SYSTEM_EVENT = "system_event"


class DeliveryStatus(str, Enum):
    QUEUED = "queued"
    SENT = "sent"
    DELIVERED = "delivered"
    FAILED = "failed"
    SIMULATED = "simulated"


class ConversationStatus(str, Enum):
    OPEN = "open"
    PAUSED = "paused"
    CLOSED = "closed"
    OPTED_OUT = "opted_out"


class Channel(str, Enum):
    WHATSAPP_SIMULATOR = "whatsapp_simulator"
    WHATSAPP_BUSINESS_ASSUMPTION = "whatsapp_business_assumption"


class SimulatorWebhookEventType(str, Enum):
    MESSAGE_RECEIVED = "message_received"
    BUTTON_CLICKED = "button_clicked"
    DOCUMENT_UPLOADED = "document_uploaded"
    OPT_OUT = "opt_out"


class SimulatorWebhookRequest(SimulationBase):
    """Request webhook dari WhatsApp Simulator."""
    event_id: str = Field(min_length=1, max_length=120)
    idempotency_key: str = Field(min_length=1, max_length=120)
    channel: Channel = Channel.WHATSAPP_SIMULATOR
    event_type: SimulatorWebhookEventType
    conversation_id: UUID
    applicant_id: UUID
    payload: dict
    occurred_at: datetime


class SimulatorWebhookResponse(SimulationBase):
    """Response webhook simulator."""
    event_id: str
    accepted: bool
    case_id: UUID | None = None
    case_state: str | None = None
    next_action: str | None = None


class WhatsAppMessageCreate(SimulationBase):
    """Request kirim pesan (agent/staff)."""
    sender_type: MessageSenderType = Field(pattern=r"^(agent|staff)$")
    message_type: MessageType = MessageType.TEXT
    content: str = Field(min_length=1, max_length=4000)
    action_key: str | None = None
    template_key: str | None = None
    idempotency_key: str = Field(min_length=1, max_length=120)


class WhatsAppMessageResponse(SimulationBase):
    """Response pesan WhatsApp."""
    id: UUID
    conversation_id: UUID
    applicant_id: UUID
    direction: MessageDirection
    sender_type: MessageSenderType
    message_type: MessageType
    content: str
    action_key: str | None = None
    template_key: str | None = None
    delivery_status: DeliveryStatus
    idempotency_key: str | None = None
    sent_at: datetime


class WhatsAppConversationResponse(SimulationBase):
    """Response percakapan WhatsApp."""
    id: UUID
    applicant_id: UUID
    recovery_case_id: UUID | None = None
    channel: Channel
    status: ConversationStatus
    started_at: datetime
    closed_at: datetime | None = None


class ConversationWithMessages(SimulationBase):
    """Percakapan dengan daftar pesan."""
    conversation: WhatsAppConversationResponse
    messages: list[WhatsAppMessageResponse]