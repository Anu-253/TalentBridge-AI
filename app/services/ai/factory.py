
"""AI service factory.

Selects the configured AI provider.
"""

from app.config.settings import Settings
from app.services.ai.base import AIService
from app.services.ai.http_provider import HttpAIService
from app.services.ai.mock import MockAIService
from app.services.ai.ml_service import MLProvider


def build_ai_service(settings: Settings) -> AIService:
    """Build the configured AI service."""

    provider = settings.ai_provider.lower()

    if provider == "mock":
        return MockAIService(settings)

    if provider == "http":
        return HttpAIService(
            settings.ai_service_url,
            settings.ai_service_timeout_seconds
        )

    if provider == "ml":
        return MLProvider(settings)

    raise RuntimeError(
        f"Unknown AI_PROVIDER '{settings.ai_provider}'. "
        "Use 'mock', 'http', or 'ml'."
    )
