import json

import httpx

from app.core.config import Settings
from app.models import Confidence, Evidence, ReasoningResult, VerificationStatus


class ReasoningEngine:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    async def analyze(self, evidence: list[Evidence]) -> ReasoningResult:
        if not self.settings.groq_api_key:
            return self._local_reasoning(evidence)
        return await self._groq_reasoning(evidence)

    def _local_reasoning(self, evidence: list[Evidence]) -> ReasoningResult:
        observed = [item for item in evidence if item.verification_status == VerificationStatus.OBSERVED]
        observations = [item.summary for item in observed] or ["No public signal was confirmed from the checked sources."]
        next_actions = [
            "Inspect observed public profiles manually for self-declared links, repositories, biographies, and contact metadata.",
            "Compare aliases, profile creation dates, and repeated URLs before merging identities.",
        ]
        hypotheses = []
        if observed:
            hypotheses.append("The subject has at least one public-source signal that may support further analyst review.")
        else:
            hypotheses.append("The subject may be absent from checked sources, unavailable, or present on sources not checked yet.")

        return ReasoningResult(
            provider="local",
            observations=observations,
            hypotheses=hypotheses,
            suggested_next_actions=next_actions,
            risk_indicators=[],
            confidence_assessment=self._confidence_assessment(evidence),
        )

    async def _groq_reasoning(self, evidence: list[Evidence]) -> ReasoningResult:
        payload = {
            "model": self.settings.groq_model,
            "messages": [
                {
                    "role": "system",
                    "content": (
                        "You are an OSINT reasoning assistant. Use only the supplied evidence. "
                        "Never invent evidence. Do not recommend intrusion, exploitation, credential collection, "
                        "account access, or offensive actions. Return compact JSON with keys: observations, "
                        "hypotheses, suggested_next_actions, risk_indicators, confidence_assessment."
                    ),
                },
                {
                    "role": "user",
                    "content": json.dumps([item.model_dump(mode="json") for item in evidence]),
                },
            ],
            "temperature": 0.1,
            "response_format": {"type": "json_object"},
        }
        headers = {
            "Authorization": f"Bearer {self.settings.groq_api_key}",
            "Content-Type": "application/json",
        }
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(
                "https://api.groq.com/openai/v1/chat/completions",
                headers=headers,
                json=payload,
            )
            response.raise_for_status()

        content = response.json()["choices"][0]["message"]["content"]
        parsed = json.loads(content)
        return ReasoningResult(provider="groq", **parsed)

    def _confidence_assessment(self, evidence: list[Evidence]) -> str:
        observed_count = sum(1 for item in evidence if item.verification_status == VerificationStatus.OBSERVED)
        high_count = sum(1 for item in evidence if item.confidence == Confidence.HIGH)
        if high_count or observed_count >= 3:
            return "Medium confidence: multiple public signals were observed, but identity correlation still requires analyst verification."
        if observed_count:
            return "Low to medium confidence: at least one public signal was observed, but corroboration is limited."
        return "Low confidence: no checked public source confirmed the subject."
