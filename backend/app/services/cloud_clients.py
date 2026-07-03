"""
Clients pour les API cloud (OpenRouter, Gemini, Hugging Face, Google Translate).

Principe directeur : dégradation gracieuse. Si une clé API n'est pas
configurée ou si l'appel échoue, chaque client bascule sur une heuristique
déterministe locale afin que l'application reste utilisable en développement
et qu'une panne cloud ne bloque jamais le flux principal.
"""

from __future__ import annotations

import hashlib
import json
import logging
import re

import httpx

from app.core.config import settings

log = logging.getLogger("ruben.cloud")

INTENTS = ["diagnostic", "medicament", "etablissement", "service"]


# ============================================================
# Classification d'intention + génération (OpenRouter)
# ============================================================
class LLMClient:
    def __init__(self):
        self.key = settings.OPENROUTER_API_KEY
        self.model = settings.OPENROUTER_MODEL
        self.base = settings.OPENROUTER_BASE_URL

    @property
    def configured(self) -> bool:
        return bool(self.key)

    async def classify(self, message: str) -> str | None:
        """Classe l'intention ; None si ambiguë et aucun LLM pour trancher."""
        if self.configured:
            try:
                return await self._classify_remote(message)
            except Exception as exc:  # noqa: BLE001
                log.warning("OpenRouter classify failed, falling back: %s", exc)
                return _heuristic_intent(message)
        return _heuristic_intent(message) if has_intent_signal(message) else None

    async def generate(self, prompt: str, system: str = "") -> str:
        if self.configured:
            try:
                return await self._generate_remote(prompt, system)
            except Exception as exc:  # noqa: BLE001
                log.warning("OpenRouter generate failed, falling back: %s", exc)
        return ""

    async def _classify_remote(self, message: str) -> str:
        system = (
            "Tu es un routeur d'intention pour une plateforme d'orientation médicale. "
            "Classe le message de l'utilisateur dans EXACTEMENT une catégorie parmi : "
            "diagnostic, medicament, etablissement, service. "
            "Réponds uniquement par le mot de la catégorie, sans ponctuation."
        )
        raw = await self._generate_remote(message, system)
        token = raw.strip().lower()
        for intent in INTENTS:
            if intent in token:
                return intent
        return _heuristic_intent(message)

    async def _generate_remote(self, prompt: str, system: str) -> str:
        headers = {
            "Authorization": f"Bearer {self.key}",
            "HTTP-Referer": "https://ruben.local",
            "X-Title": "RUBEN",
        }
        messages = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})
        async with httpx.AsyncClient(timeout=45.0) as client:
            resp = await client.post(
                f"{self.base}/chat/completions",
                headers=headers,
                json={"model": self.model, "messages": messages, "temperature": 0.2},
            )
            resp.raise_for_status()
            return resp.json()["choices"][0]["message"]["content"]


def _heuristic_intent(message: str) -> str:
    m = message.lower()
    med_kw = ["médicament", "medicament", "paracétamol", "paracetamol", "pharmacie",
              "comprimé", "sirop", "acheter", "vendez", "stock", "antibiotique"]
    ets_kw = ["hôpital", "hopital", "clinique", "laboratoire", "établissement",
              "etablissement", "centre de santé", "urgences les plus proches", "proche de moi"]
    svc_kw = ["service de", "cardiologie", "pédiatrie", "pediatrie", "gynéco", "maternité",
              "radiologie", "scanner", "consultation de", "spécialiste"]
    diag_kw = ["mal", "douleur", "fièvre", "fievre", "symptôme", "symptome", "toux",
               "vomis", "tête", "tete", "ventre", "diarrhée", "diarrhee", "je me sens", "malade"]

    def score(words):
        return sum(1 for w in words if w in m)

    scores = {
        "medicament": score(med_kw),
        "etablissement": score(ets_kw),
        "service": score(svc_kw),
        "diagnostic": score(diag_kw),
    }
    best = max(scores, key=scores.get)
    return best if scores[best] > 0 else "diagnostic"


def has_intent_signal(message: str) -> bool:
    """True si le message contient au moins un mot-clé exploitable (anti-ambiguïté)."""
    return _heuristic_intent_score(message) > 0


def _heuristic_intent_score(message: str) -> int:
    m = message.lower()
    all_kw = ["médicament", "medicament", "pharmacie", "hôpital", "hopital", "clinique",
              "laboratoire", "établissement", "service", "cardiologie", "pédiatrie",
              "mal", "douleur", "fièvre", "fievre", "symptôme", "symptome", "toux",
              "malade", "vomis", "diarrhée", "diarrhee", "urgences", "maternité"]
    return sum(1 for w in all_kw if w in m)


# ============================================================
# Embeddings (Gemini)
# ============================================================
class EmbeddingClient:
    def __init__(self):
        self.key = settings.GEMINI_API_KEY
        self.model = settings.GEMINI_EMBEDDING_MODEL

    @property
    def configured(self) -> bool:
        return bool(self.key)

    async def embed(self, text: str) -> list[float]:
        if self.configured:
            try:
                return await self._embed_remote(text)
            except Exception as exc:  # noqa: BLE001
                log.warning("Gemini embed failed, falling back: %s", exc)
        return _deterministic_embedding(text)

    async def _embed_remote(self, text: str) -> list[float]:
        url = (
            f"https://generativelanguage.googleapis.com/v1beta/{self.model}:embedContent"
            f"?key={self.key}"
        )
        payload = {"model": self.model, "content": {"parts": [{"text": text}]}}
        async with httpx.AsyncClient(timeout=45.0) as client:
            resp = await client.post(url, json=payload)
            resp.raise_for_status()
            values = resp.json()["embedding"]["values"]
        return _fit_dim(values, 768)


def _deterministic_embedding(text: str, dim: int = 768) -> list[float]:
    """Pseudo-embedding stable dérivé d'un hash — pour le mode dégradé."""
    vec: list[float] = []
    seed = text.lower().encode()
    counter = 0
    while len(vec) < dim:
        h = hashlib.sha256(seed + counter.to_bytes(4, "big")).digest()
        for b in h:
            vec.append((b / 127.5) - 1.0)
            if len(vec) >= dim:
                break
        counter += 1
    norm = sum(x * x for x in vec) ** 0.5 or 1.0
    return [x / norm for x in vec]


def _fit_dim(values: list[float], dim: int) -> list[float]:
    if len(values) == dim:
        return values
    if len(values) > dim:
        return values[:dim]
    return values + [0.0] * (dim - len(values))


# ============================================================
# LLM médical (Hugging Face) avec fallback OpenRouter
# ============================================================
class MedicalLLMClient:
    def __init__(self, fallback: LLMClient):
        self.token = settings.HUGGINGFACE_API_TOKEN
        self.model = settings.HUGGINGFACE_MODEL
        self.url = settings.HUGGINGFACE_INFERENCE_URL
        self.fallback = fallback

    @property
    def configured(self) -> bool:
        return bool(self.token)

    async def reason(self, prompt: str, system: str) -> str:
        if self.configured:
            try:
                return await self._reason_remote(f"{system}\n\n{prompt}")
            except Exception as exc:  # noqa: BLE001
                log.warning("HuggingFace reason failed, falling back to OpenRouter: %s", exc)
        text = await self.fallback.generate(prompt, system)
        return text

    async def _reason_remote(self, full_prompt: str) -> str:
        headers = {"Authorization": f"Bearer {self.token}"}
        async with httpx.AsyncClient(timeout=70.0) as client:
            resp = await client.post(
                f"{self.url}{self.model}",
                headers=headers,
                json={"inputs": full_prompt, "parameters": {"max_new_tokens": 400}},
            )
            resp.raise_for_status()
            data = resp.json()
        if isinstance(data, list) and data and "generated_text" in data[0]:
            return data[0]["generated_text"]
        return json.dumps(data)


# ============================================================
# Traduction (Google Translate / LibreTranslate)
# ============================================================
class TranslateClient:
    def __init__(self):
        self.key = settings.GOOGLE_TRANSLATE_API_KEY
        self.use_libre = settings.USE_LIBRETRANSLATE
        self.libre_url = settings.LIBRETRANSLATE_URL

    @property
    def configured(self) -> bool:
        return bool(self.key) or self.use_libre

    async def detect(self, text: str) -> str:
        if self.key:
            try:
                async with httpx.AsyncClient(timeout=20.0) as client:
                    resp = await client.post(
                        "https://translation.googleapis.com/language/translate/v2/detect",
                        params={"key": self.key}, data={"q": text},
                    )
                    resp.raise_for_status()
                    return resp.json()["data"]["detections"][0][0]["language"]
            except Exception as exc:  # noqa: BLE001
                log.warning("Translate detect failed: %s", exc)
        return _heuristic_lang(text)

    async def translate(self, text: str, target: str, source: str | None = None) -> tuple[str, bool]:
        """Retourne (texte, succès). En cas d'échec renvoie le texte original + False."""
        if source == target:
            return text, True
        if self.key:
            try:
                async with httpx.AsyncClient(timeout=30.0) as client:
                    resp = await client.post(
                        "https://translation.googleapis.com/language/translate/v2",
                        params={"key": self.key},
                        data={"q": text, "target": target, **({"source": source} if source else {})},
                    )
                    resp.raise_for_status()
                    return resp.json()["data"]["translations"][0]["translatedText"], True
            except Exception as exc:  # noqa: BLE001
                log.warning("Translate failed: %s", exc)
        if self.use_libre:
            try:
                async with httpx.AsyncClient(timeout=30.0) as client:
                    resp = await client.post(
                        f"{self.libre_url}/translate",
                        json={"q": text, "source": source or "auto", "target": target, "format": "text"},
                    )
                    resp.raise_for_status()
                    return resp.json()["translatedText"], True
            except Exception as exc:  # noqa: BLE001
                log.warning("LibreTranslate failed: %s", exc)
        return text, False


def _heuristic_lang(text: str) -> str:
    en_markers = re.findall(r"\b(the|and|i have|pain|fever|headache|hospital|medicine|where)\b", text.lower())
    fr_markers = re.findall(r"\b(le|la|les|j'ai|douleur|fièvre|mal|où|hôpital|médicament)\b", text.lower())
    return "en" if len(en_markers) > len(fr_markers) else "fr"


# Singletons
llm_client = LLMClient()
embedding_client = EmbeddingClient()
medical_llm = MedicalLLMClient(llm_client)
translate_client = TranslateClient()
