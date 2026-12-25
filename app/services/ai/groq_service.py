
import json
import os

from groq import Groq

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass


class GroqServiceError(Exception):
    """Raised when Groq cannot generate career advice."""


class GroqCareerAdvisor:

    def __init__(self):
        api_key = os.getenv("GROQ_API_KEY")

        if not api_key:
            raise GroqServiceError(
                "GROQ_API_KEY is missing. Add it to your .env file."
            )

        self.model = os.getenv(
            "GROQ_MODEL",
            "openai/gpt-oss-120b"
        )

        self.client = Groq(
            api_key=api_key,
            timeout=45.0,
            max_retries=1
        )

    def generate_advice(
        self,
        candidate: dict,
        job: dict,
        match_result: dict,
        skill_gap_result: dict
    ) -> str:

        context = {
            "candidate": candidate,
            "job": job,
            "match_result": match_result,
            "skill_gap": skill_gap_result
        }

        messages = [
            {
                "role": "system",
                "content": (
                    "You are TalentBridge AI, an expert career advisor. "
                    "Analyze the candidate's skills against the job. "
                    "Explain their strengths, missing skills and "
                    "partially matching skills. Provide a practical, "
                    "personalized learning roadmap with priorities. "
                    "Never invent qualifications or claim the "
                    "candidate has skills that are not provided. "
                    "Use clear headings and beginner-friendly language."
                )
            },
            {
                "role": "user",
                "content": (
                    "Generate personalized career improvement advice "
                    "using this candidate and job analysis:\n"
                    + json.dumps(context, indent=2)
                )
            }
        ]

        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=0.4,
                max_completion_tokens=1200
            )

            advice = response.choices[0].message.content

            if not advice:
                raise GroqServiceError(
                    "Groq returned an empty response."
                )

            return advice.strip()

        except GroqServiceError:
            raise
        except Exception as error:
            raise GroqServiceError(
                "Groq request failed. Check the API key, model and connection."
            ) from error
