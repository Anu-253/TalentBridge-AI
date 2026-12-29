"""Optional, explicit advice. Only allowlisted canonical skill labels leave the app."""
import json
from groq import Groq
from app.services.skill_vocab import VOCAB

class AdviceUnavailable(Exception):
    pass

def advice(settings, match):
    if not settings.groq_enabled or not settings.groq_api_key.strip():
        raise AdviceUnavailable()
    context = {"score": match.score}
    for field in ("requiredMatched", "preferredMatched", "requiredMissing", "preferredMissing"):
        context[field] = [x for x in getattr(match, field) if x in VOCAB][:50]
    try:
        with Groq(api_key=settings.groq_api_key, timeout=20, max_retries=0) as client:
            response = client.chat.completions.create(
                model=settings.groq_model, temperature=0.3, max_completion_tokens=900,
                messages=[
                    {"role": "system", "content": "Give a short career learning plan based only on these skill labels. Prioritize missing required skills, distinguish optional skills, never invent qualifications. Plain text only."},
                    {"role": "user", "content": json.dumps(context)},
                ])
            text = (response.choices[0].message.content or "").strip()
            if text:
                return text
    except Exception:
        raise AdviceUnavailable() from None
    raise AdviceUnavailable()
