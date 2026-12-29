from app.config.settings import Settings
from app.services.ai.base import AIService
from app.services.ai.http_provider import HttpAIService
from app.services.ai.mock import MockAIService


def build_ai_service(settings: Settings) -> AIService:
    provider = settings.ai_provider.lower()
    if provider == "ml":
        from app.services.ai.ml_service import MLProvider
        return MLProvider(settings)
    if provider == "mock":
        return MockAIService(settings)
    if provider == "http":
        return HttpAIService(settings.ai_service_url, settings.ai_service_timeout_seconds)
    raise RuntimeError(f"Unknown AI_PROVIDER '{settings.ai_provider}' (use 'ml', 'mock' or 'http')")
