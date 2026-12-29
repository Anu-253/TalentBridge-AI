from fastapi import Request

from app.services.ai.base import AIService


def get_ai(request: Request) -> AIService:
    return request.app.state.ai
