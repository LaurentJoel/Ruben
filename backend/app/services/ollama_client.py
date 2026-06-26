import asyncio
import logging

import httpx

from app.core.config import settings

log = logging.getLogger(__name__)

_RETRY_DELAYS = [1, 2, 4]


class ServiceUnavailableError(Exception):
    pass


class OllamaClient:
    def __init__(self):
        self.base_url = settings.OLLAMA_BASE_URL

    async def embed(self, text: str) -> list[float]:
        return await self._with_retry(self._embed, text)

    async def generate(self, prompt: str, system: str = "") -> str:
        return await self._with_retry(self._generate, prompt, system)

    async def _embed(self, text: str) -> list[float]:
        async with httpx.AsyncClient(timeout=60.0) as client:
            resp = await client.post(
                f"{self.base_url}/api/embeddings",
                json={"model": "nomic-embed-text", "prompt": text},
            )
            resp.raise_for_status()
            return resp.json()["embedding"]

    async def _generate(self, prompt: str, system: str) -> str:
        async with httpx.AsyncClient(timeout=120.0) as client:
            resp = await client.post(
                f"{self.base_url}/api/generate",
                json={
                    "model": "mistral",
                    "prompt": prompt,
                    "system": system,
                    "stream": False,
                },
            )
            resp.raise_for_status()
            return resp.json()["response"]

    async def _with_retry(self, fn, *args):
        last_exc = None
        for i, delay in enumerate([0] + _RETRY_DELAYS):
            if delay:
                await asyncio.sleep(delay)
            try:
                return await fn(*args)
            except (httpx.ConnectError, httpx.TimeoutException, httpx.HTTPStatusError) as exc:
                last_exc = exc
                log.warning("Ollama tentative %d/%d échouée : %s", i + 1, len(_RETRY_DELAYS) + 1, exc)
        raise ServiceUnavailableError(f"Ollama indisponible après retries : {last_exc}") from last_exc


ollama_client = OllamaClient()
