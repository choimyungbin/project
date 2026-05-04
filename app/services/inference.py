import asyncio
from dataclasses import dataclass
from typing import Any

import httpx

from app.core.config import Settings


@dataclass(frozen=True)
class InferenceResult:
    text: str
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0


class InferenceClient:
    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._client = httpx.AsyncClient(
            base_url=str(settings.vllm_base_url).rstrip("/"),
            timeout=settings.request_timeout_seconds,
        )

    @property
    def backend_name(self) -> str:
        return "mock" if self._settings.mock_inference else "vllm-openai-compatible"

    async def generate(
        self, prompt: str, max_tokens: int, temperature: float
    ) -> InferenceResult:
        if self._settings.mock_inference:
            await asyncio.sleep(0.05)
            return InferenceResult(
                text=f"mock response: {prompt[:200]}",
                prompt_tokens=len(prompt.split()),
                completion_tokens=3,
                total_tokens=len(prompt.split()) + 3,
            )

        headers = {}
        if self._settings.vllm_api_key:
            headers["Authorization"] = f"Bearer {self._settings.vllm_api_key}"

        payload: dict[str, Any] = {
            "model": self._settings.vllm_model,
            "messages": [{"role": "user", "content": prompt}],
            "max_tokens": max_tokens,
            "temperature": temperature,
        }
        response = await self._client.post("/chat/completions", json=payload, headers=headers)
        response.raise_for_status()
        data = response.json()
        usage = data.get("usage") or {}
        return InferenceResult(
            text=data["choices"][0]["message"]["content"],
            prompt_tokens=usage.get("prompt_tokens", 0),
            completion_tokens=usage.get("completion_tokens", 0),
            total_tokens=usage.get("total_tokens", 0),
        )

    async def close(self) -> None:
        await self._client.aclose()
