from __future__ import annotations

import os
from dataclasses import dataclass, field
from typing import List, Set, Tuple

from dotenv import load_dotenv

load_dotenv()


def _get_int(key: str, default: int) -> int:
    raw = os.getenv(key)
    if raw is None:
        return default
    try:
        return int(raw)
    except ValueError:
        return default


def _get_float(key: str, default: float) -> float:
    raw = os.getenv(key)
    if raw is None:
        return default
    try:
        return float(raw)
    except ValueError:
        return default


def _get_bool(key: str, default: bool) -> bool:
    raw = os.getenv(key)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


@dataclass(frozen=True)
class Settings:
    """Centralized configuration for the Gemini-powered RAG engine and UI."""

    # ------------------------------------------------------------------
    # Google Gemini API & Models
    # ------------------------------------------------------------------
    google_api_key: str = field(default_factory=lambda: os.getenv("GOOGLE_API_KEY", ""))

    available_chat_models: Tuple[str, ...] = (
        "gemini-3.8-flash",
    )
    default_chat_model: str = field(
        default_factory=lambda: os.getenv("CHAT_MODEL", "gemini-3.8-flash")
    )

    available_embedding_models: Tuple[str, ...] = (
        "gemini-embedding-2",
        "gemini-embedding-001",
    )
    default_embedding_model: str = field(
        default_factory=lambda: os.getenv("EMBEDDING_MODEL", "gemini-embedding-2")
    )

    default_temperature: float = field(default_factory=lambda: _get_float("TEMPERATURE", 0.2))
    min_temperature: float = 0.0
    max_temperature: float = 1.0

    # ------------------------------------------------------------------
    # Persistence, Network Resilience & Quota Optimization
    # ------------------------------------------------------------------
    index_dir: str = field(default_factory=lambda: os.getenv("INDEX_DIR", "faiss_index"))
    request_timeout: int = field(default_factory=lambda: _get_int("REQUEST_TIMEOUT", 60))
    connection_retries: int = field(default_factory=lambda: _get_int("CONNECTION_RETRIES", 3))
    default_stream_responses: bool = field(
        default_factory=lambda: _get_bool("STREAM_RESPONSES", False)
    )
    default_query_rewriting: bool = field(
        default_factory=lambda: _get_bool("ENABLE_QUERY_REWRITING", False)
    )

    # ------------------------------------------------------------------
    # Document Ingestion, Chunking & Rate-Limit Protection
    # ------------------------------------------------------------------
    supported_extensions: Set[str] = field(
        default_factory=lambda: {".pdf", ".txt", ".md", ".csv", ".docx"}
    )
    chunk_separators: Tuple[str, ...] = ("\n\n", "\n", ". ", " ", "")

    default_chunk_size: int = field(default_factory=lambda: _get_int("CHUNK_SIZE", 1000))
    min_chunk_size: int = 300
    max_chunk_size: int = 2500
    chunk_size_step: int = 100

    default_chunk_overlap: int = field(default_factory=lambda: _get_int("CHUNK_OVERLAP", 200))
    min_chunk_overlap: int = 0
    max_chunk_overlap: int = 500
    chunk_overlap_step: int = 50

    embedding_batch_size: int = field(
        default_factory=lambda: _get_int("EMBEDDING_BATCH_SIZE", 20)
    )
    embedding_batch_delay: float = field(
        default_factory=lambda: _get_float("EMBEDDING_BATCH_DELAY", 1.0)
    )
    max_retries: int = 3
    retry_base_delay: float = 5.0

    # ------------------------------------------------------------------
    # Retrieval & Chat Behavior
    # ------------------------------------------------------------------
    default_top_k: int = field(default_factory=lambda: _get_int("TOP_K", 5))
    min_top_k: int = 1
    max_top_k: int = 12

    history_window: int = 6
    excerpt_max_chars: int = 350

    # ------------------------------------------------------------------
    # System Prompts
    # ------------------------------------------------------------------
    condense_system_prompt: str = (
        "Given the conversation history and the latest user question, "
        "rewrite the question so it is completely self-contained for document search. "
        "Keep the exact same language as the user's question. "
        "Do NOT answer the question. Return only the standalone query."
    )

    qa_system_prompt: str = (
        "You are an expert AI data assistant. Answer the user's question accurately "
        "using ONLY the provided context extracted from their uploaded datasets.\n\n"
        "Rules:\n"
        "1. Ground every factual claim strictly in the provided context.\n"
        "2. Cite source numbers inline like [Source 1] where helpful.\n"
        "3. Respond in the same language as the user's question.\n"
        "4. If the answer cannot be found in the context, clearly state that the "
        "information is not present in the uploaded datasets.\n"
        "5. Keep responses well-structured, concise, and professional.\n\n"
        "Context:\n{context}"
    )

    # ------------------------------------------------------------------
    # UI Configuration
    # ------------------------------------------------------------------
    page_title: str = "DocuMind RAG | Gemini AI Assistant"
    page_icon: str = "🧠"
    app_name: str = "DocuMind RAG"
    app_subtitle: str = "Powered by Google Gemini API"

    starter_prompts: Tuple[str, ...] = (
        "Provide an executive summary of the uploaded datasets.",
        "What are the key metrics, figures, or dates mentioned?",
        "List the top risks, issues, or recommendations in these documents.",
    )

    @property
    def allowed_file_types(self) -> List[str]:
        return sorted(ext.lstrip(".") for ext in self.supported_extensions)

    def get_chat_model_options(self) -> List[str]:
        options = list(self.available_chat_models)
        if self.default_chat_model not in options:
            options.insert(0, self.default_chat_model)
        return options

    def get_embedding_model_options(self) -> List[str]:
        options = list(self.available_embedding_models)
        if self.default_embedding_model not in options:
            options.insert(0, self.default_embedding_model)
        return options


settings = Settings()