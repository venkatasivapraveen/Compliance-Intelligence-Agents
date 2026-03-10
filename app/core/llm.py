"""LLM client factory for Google Gemini / Grok providers."""

from __future__ import annotations

from typing import Literal

from langchain.chat_models.base import BaseChatModel
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_groq import ChatGroq

from app.core.config import settings

Provider = Literal["google", "grok"]


def build_llm(provider: Provider | None = None) -> BaseChatModel:
    """Return a chat model instance based on configuration."""

    provider = provider or settings.llm_provider.lower()

    if provider == "google":
        if not settings.google_api_key:
            raise ValueError("GOOGLE_API_KEY is required for Google provider")
        return ChatGoogleGenerativeAI(
            model=settings.google_model,
            google_api_key=settings.google_api_key,
            temperature=0.2,
        )

    if provider == "grok":
        if not settings.grok_api_key:
            raise ValueError("GROK_API_KEY is required for Grok provider")
        return ChatGroq(
            model=settings.grok_model,
            groq_api_key=settings.grok_api_key,
            temperature=0.2,
        )

    raise ValueError(f"Unsupported LLM provider: {provider}")
