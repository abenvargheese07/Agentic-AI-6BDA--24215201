"""BDA403-6N Lab 2: Gemini Chat Completions package powered by the OpenAI Python SDK."""

from .assistant import (
    APIResponseError,
    AssistantError,
    AssistantResponse,
    AuthenticationFailureError,
    ChatAssistant,
    ConnectionFailureError,
    InvalidInputError,
    InvalidRequestError,
    RateLimitExceededError,
    load_default_system_prompt,
)
from .config import (
    GEMINI_BASE_URL,
    GEMINI_MODEL,
    APIConfig,
    ConfigurationError,
    create_openai_client,
    load_api_config,
    mask_api_key,
)
from .memory import ConversationMemory

# Re-export public package symbols so callers can import directly from `src`.
__all__ = [
    "APIConfig",
    "APIResponseError",
    "AssistantError",
    "AssistantResponse",
    "AuthenticationFailureError",
    "ChatAssistant",
    "ConfigurationError",
    "ConnectionFailureError",
    "ConversationMemory",
    "GEMINI_BASE_URL",
    "GEMINI_MODEL",
    "InvalidInputError",
    "InvalidRequestError",
    "RateLimitExceededError",
    "create_openai_client",
    "load_api_config",
    "load_default_system_prompt",
    "mask_api_key",
]
