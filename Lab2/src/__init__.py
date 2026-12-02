"""BDA403-6N Lab 2: OpenAI API Chat Completions package."""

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
from .config import APIConfig, ConfigurationError, PROVIDER_PRESETS, load_api_config, mask_api_key
from .memory import ConversationMemory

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
    "InvalidInputError",
    "InvalidRequestError",
    "PROVIDER_PRESETS",
    "RateLimitExceededError",
    "load_api_config",
    "load_default_system_prompt",
    "mask_api_key",
]
