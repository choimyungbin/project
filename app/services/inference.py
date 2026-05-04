import asyncio
from typing import Any

import httpx

from app.core.config import Settings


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

    async def generate(self, prompt: str, max_tokens: int, temperature: float) -> str:
        if self._settings.mock_inference:
            await asyncio.sleep(0.05)
            return f"mock response: {prompt[:200]}"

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
        return data["choices"][0]["message"]["content"]

    async def close(self) -> None:
        await self._client.aclose()

