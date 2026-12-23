"""AI Agent package untuk SIM Recovery Agent.

Public API:
- SIMRecoveryAgent: Main agent class
- generate_recovery_message: Entry point function
- build_agent_context: Context builder
- AgentContext: Context model
- AgentResponse: Response model
- SYSTEM_PROMPT: System prompt kanonik
- FALLBACK_TEMPLATES: Fallback templates
"""

from app.ai_agent.agent import (
    SIMRecoveryAgent,
    generate_recovery_message,
    get_agent,
)
from app.ai_agent.context import (
    AgentContext,
    build_agent_context,
    get_reason_label,
    get_recommended_action,
)
from app.ai_agent.prompts import (
    SYSTEM_PROMPT,
    FALLBACK_TEMPLATES,
    AgentResponse,
    build_fallback_response,
    get_fallback_message,
    get_fallback_action,
)

__all__ = [
    # Agent
    "SIMRecoveryAgent",
    "generate_recovery_message",
    "get_agent",
    # Context
    "AgentContext",
    "build_agent_context",
    "get_reason_label",
    "get_recommended_action",
    # Prompts
    "SYSTEM_PROMPT",
    "FALLBACK_TEMPLATES",
    "AgentResponse",
    "build_fallback_response",
    "get_fallback_message",
    "get_fallback_action",
]
