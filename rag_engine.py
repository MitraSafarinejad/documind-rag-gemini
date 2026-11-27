from __future__ import annotations

import json
import os
import shutil
import tempfile
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Callable, Dict, Generator, List, Optional, Tuple, TypeVar

from langchain_community.document_loaders import (
    CSVLoader,
    Docx2txtLoader,
    PyPDFLoader,
    TextLoader,
)
from langchain_community.vectorstores import FAISS
from langchain_core.documents import Document
from langchain_core.messages import AIMessage, HumanMessage
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_google_genai import ChatGoogleGenerativeAI, GoogleGenerativeAIEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter

from config import settings

T = TypeVar("T")


@dataclass
class IndexStats:
    """Metadata summary for the indexed knowledge base."""

    file_names: List[str] = field(default_factory=list)
    total_documents: int = 0
    total_chunks: int = 0
    embedding_model: str = settings.default_embedding_model
    chunk_size: int = settings.default_chunk_size
    chunk_overlap: int = settings.default_chunk_overlap

    def to_dict(self) -> Dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict) -> IndexStats:
        return cls(
            file_names=list(data.get("file_names", [])),
            total_documents=int(data.get("total_documents", 0)),
            total_chunks=int(data.get("total_chunks", 0)),
            embedding_model=str(data.get("embedding_model", settings.default_embedding_model)),
            chunk_size=int(data.get("chunk_size", settings.default_chunk_size)),
            chunk_overlap=int(data.get("chunk_overlap", settings.default_chunk_overlap)),
        )


@dataclass
class SourceReference:
    """Structured citation returned alongside every RAG response."""

    source: str
    page: Optional[int]
    relevance_pct: float
    excerpt: str


class RAGEngine:
    """Resilient RAG engine powered by Google Gemini API and persistent local FAISS."""

    STATS_FILENAME = "index_stats.json"

    def __init__(
        self,
        api_key: Optional[str] = None,
        chat_model: str = settings.default_chat_model,
        embedding_model: str = settings.default_embedding_model,
        temperature: float = settings.default_temperature,
    ) -> None:
        resolved_key = (api_key or settings.google_api_key).strip()
        if not resolved_key:
            raise ValueError("A valid Google Gemini API key is required.")

        self.api_key = resolved_key
        self.chat_model = chat_model
        self.embedding_model = embedding_model
        self.temperature = temperature

        self.embeddings = GoogleGenerativeAIEmbeddings(
            model=self.embedding_model,
            google_api_key=self.api_key,
        )
        self.llm = self._build_llm()
        self.vector_store: Optional[FAISS] = None
        self.stats: Optional[IndexStats] = None

    def _build_llm(self) -> ChatGoogleGenerativeAI:
        return ChatGoogleGenerativeAI(
            model=self.chat_model,
            temperature=self.temperature,
            google_api_key=self.api_key,
            timeout=settings.request_timeout,
            max_retries=1,
        )

    @staticmethod
    def _extract_text(content: object) -> str:
        """Safely extract text from string or structured Gemini content blocks."""
        if isinstance(content, str):
            return content
        if isinstance(content, list):
            parts: List[str] = []
            for block in content:
                if isinstance(block, str):
                    parts.append(block)
                elif isinstance(block, dict):
                    if block.get("type") == "thinking":
                        continue
                    text_val = block.get("text")
                    if text_val:
                        parts.append(str(text_val))
            return "".join(parts)
        return ""

    @staticmethod
    def _is_rate_limit_error(exc: Exception) -> bool:
        msg = str(exc).lower()
        return any(token in msg for token in ("429", "resource_exhausted", "quota", "rate"))

    @staticmethod
    def _is_connection_error(exc: Exception) -> bool:
        msg = str(exc).lower()
        return any(
            token in msg
            for token in (
                "10054",
                "connection",
                "reset",
                "remote host",
                "eof",
                "broken pipe",
                "timed out",
                "timeout",
                "disconnected",
                "ssl",
                "protocol",
            )
        )

    def _call_with_retry(self, func: Callable[[], T], retries: Optional[int] = None) -> T:
        """Retry transient network disconnects (e.g. WinError 10054) with backoff."""
        max_attempts = retries if retries is not None else settings.connection_retries
        for attempt in range(max_attempts):
            try:
                return func()
            except Exception as exc:
                if not self._is_connection_error(exc) or attempt >= max_attempts - 1:
                    raise
                time.sleep(1.5 * (attempt + 1))
        raise RuntimeError("Unexpected failure in retry wrapper.")

    def update_chat_model(
        self,
        chat_model: str,
        temperature: float,
        api_key: Optional[str] = None,
    ) -> None:
        """Update Gemini chat model, temperature, or API key without re-embedding."""
        resolved_key = (api_key or self.api_key).strip()
        if (
            chat_model == self.chat_model
            and temperature == self.temperature
            and resolved_key == self.api_key
        ):
            return
        self.chat_model = chat_model
        self.temperature = temperature
        if resolved_key and resolved_key != self.api_key:
            self.api_key = resolved_key
            self.embeddings = GoogleGenerativeAIEmbeddings(
                model=self.embedding_model,
                google_api_key=self.api_key,
            )
            if self.vector_store is not None:
                self.vector_store.embedding_function = self.embeddings
        self.llm = self._build_llm()

    @property
    def is_ready(self) -> bool:
        return self.vector_store is not None and self.stats is not None

    # ------------------------------------------------------------------
    # Disk Persistence (Prevents Re-Embedding After Restarts)
    # ------------------------------------------------------------------
    @classmethod
    def has_saved_index(cls, index_dir: str = settings.index_dir) -> bool:
        base = Path(index_dir)
        return (base / "index.faiss").exists() and (base / cls.STATS_FILENAME).exists()

    @classmethod
    def delete_saved_index(cls, index_dir: str = settings.index_dir) -> None:
        base = Path(index_dir)
        if base.exists():
            shutil.rmtree(base, ignore_errors=True)

    def save_to_disk(self, index_dir: str = settings.index_dir) -> None:
        if not self.vector_store or not self.stats:
            return
        base = Path(index_dir)
        base.mkdir(parents=True, exist_ok=True)
        self.vector_store.save_local(str(base))
        stats_path = base / self.STATS_FILENAME
        stats_path.write_text(
            json.dumps(self.stats.to_dict(), indent=2),
            encoding="utf-8",
        )

    @classmethod
    def load_from_disk(
        cls,
        api_key: str,
        chat_model: str = settings.default_chat_model,
        temperature: float = settings.default_temperature,
        index_dir: str = settings.index_dir,
    ) -> RAGEngine:
        base = Path(index_dir)
        stats_path = base / cls.STATS_FILENAME
        if not cls.has_saved_index(index_dir):
            raise FileNotFoundError(f"No saved FAISS index found in '{index_dir}'.")

        stats_data = json.loads(stats_path.read_text(encoding="utf-8"))
        stats = IndexStats.from_dict(stats_data)

        engine = cls(
            api_key=api_key,
            chat_model=chat_model,
            embedding_model=stats.embedding_model,
            temperature=temperature,
        )
        engine.vector_store = FAISS.load_local(
            str(base),
            engine.embeddings,
            allow_dangerous_deserialization=True,
        )
        engine.stats = stats
        return engine

    # ------------------------------------------------------------------
    # 1. Ingestion, Chunking & Gemini Embedding
    # ------------------------------------------------------------------
    def _load_single_file(self, file_name: str, file_bytes: bytes) -> List[Document]:
        ext = Path(file_name).suffix.lower()
        if ext not in settings.supported_extensions:
            raise ValueError(f"Unsupported file format: {ext}")

        with tempfile.NamedTemporaryFile(delete=False, suffix=ext) as tmp:
            tmp.write(file_bytes)
            tmp_path = tmp.name

        try:
            if ext == ".pdf":
                docs = PyPDFLoader(tmp_path).load()
            elif ext in {".txt", ".md"}:
                try:
                    docs = TextLoader(tmp_path, encoding="utf-8-sig").load()
                except UnicodeDecodeError:
                    docs = TextLoader(tmp_path, encoding="latin-1").load()
            elif ext == ".csv":
                try:
                    docs = CSVLoader(tmp_path, encoding="utf-8-sig").load()
                except UnicodeDecodeError:
                    docs = CSVLoader(tmp_path, encoding="latin-1").load()
            elif ext == ".docx":
                docs = Docx2txtLoader(tmp_path).load()
            else:
                docs = []

            for doc in docs:
                doc.metadata["source"] = file_name
            return docs
        finally:
            if os.path.exists(tmp_path):
                os.remove(tmp_path)

    def _embed_batch_with_retry(
        self,
        vector_store: Optional[FAISS],
        batch: List[Document],
        on_stage: Optional[Callable[[str], None]] = None,
    ) -> FAISS:
        """Embed a batch with exponential backoff on rate limits or transient drops."""
        for attempt in range(settings.max_retries + 1):
            try:
                if vector_store is None:
                    return FAISS.from_documents(
                        batch,
                        self.embeddings,
                        normalize_L2=True,
                    )
                vector_store.add_documents(batch)
                return vector_store
            except Exception as exc:
                is_retryable = self._is_rate_limit_error(exc) or self._is_connection_error(exc)
                if not is_retryable or attempt >= settings.max_retries:
                    raise
                wait_seconds = settings.retry_base_delay * (2**attempt)
                reason = "Rate limit reached" if self._is_rate_limit_error(exc) else "Connection interrupted"
                if on_stage:
                    on_stage(
                        f"{reason}. Waiting {wait_seconds:.0f}s before retrying "
                        f"(attempt {attempt + 1}/{settings.max_retries})..."
                    )
                time.sleep(wait_seconds)

        raise RuntimeError("Unexpected failure during embedding retry loop.")

    def ingest_and_embed(
        self,
        uploaded_files: List[Tuple[str, bytes]],
        chunk_size: int = settings.default_chunk_size,
        chunk_overlap: int = settings.default_chunk_overlap,
        batch_size: int = settings.embedding_batch_size,
        batch_delay: float = settings.embedding_batch_delay,
        save_dir: Optional[str] = settings.index_dir,
        on_stage: Optional[Callable[[str], None]] = None,
        on_progress: Optional[Callable[[int, int], None]] = None,
    ) -> IndexStats:
        """Load datasets, chunk text, embed with Gemini, build FAISS, and save to disk."""
        if not uploaded_files:
            raise ValueError("Please upload at least one dataset file.")

        if chunk_overlap >= chunk_size:
            raise ValueError("chunk_overlap must be strictly smaller than chunk_size.")

        if on_stage:
            on_stage("Reading and parsing uploaded datasets...")

        all_docs: List[Document] = []
        file_names: List[str] = []
        for file_name, file_bytes in uploaded_files:
            docs = self._load_single_file(file_name, file_bytes)
            all_docs.extend(docs)
            file_names.append(file_name)

        if not all_docs:
            raise ValueError("No readable text could be extracted from the uploaded files.")

        if on_stage:
            on_stage("Splitting documents into semantic chunks...")

        splitter = RecursiveCharacterTextSplitter(
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
            separators=list(settings.chunk_separators),
        )
        chunks = splitter.split_documents(all_docs)
        chunks = [c for c in chunks if c.page_content and c.page_content.strip()]

        if not chunks:
            raise ValueError("Document chunking produced zero non-empty text chunks.")

        if on_stage:
            on_stage(
                f"Generating Gemini embeddings ({self.embedding_model}) "
                f"for {len(chunks)} chunks..."
            )

        vector_store: Optional[FAISS] = None
        total = len(chunks)

        for start in range(0, total, batch_size):
            batch = chunks[start : start + batch_size]
            vector_store = self._embed_batch_with_retry(vector_store, batch, on_stage=on_stage)

            processed = min(start + batch_size, total)
            if on_progress:
                on_progress(processed, total)

            if processed < total and batch_delay > 0:
                time.sleep(batch_delay)

        self.vector_store = vector_store
        self.stats = IndexStats(
            file_names=file_names,
            total_documents=len(all_docs),
            total_chunks=total,
            embedding_model=self.embedding_model,
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
        )

        if save_dir:
            if on_stage:
                on_stage("Saving FAISS index locally for reuse across restarts...")
            self.save_to_disk(save_dir)

        return self.stats

    # ------------------------------------------------------------------
    # 2. Retrieval & Resilient Generation
    # ------------------------------------------------------------------
    def _build_lc_history(self, chat_history: List[Dict[str, str]]) -> list:
        lc_history = []
        for msg in chat_history[-settings.history_window :]:
            if msg["role"] == "user":
                lc_history.append(HumanMessage(content=msg["content"]))
            elif msg["role"] == "assistant":
                lc_history.append(AIMessage(content=msg["content"]))
        return lc_history

    def _rewrite_query(
        self,
        question: str,
        chat_history: List[Dict[str, str]],
    ) -> str:
        """Condense follow-up questions into a standalone retrieval query."""
        has_assistant_turn = any(m["role"] == "assistant" for m in chat_history)
        if not has_assistant_turn:
            return question

        lc_history = self._build_lc_history(chat_history)
        condense_prompt = ChatPromptTemplate.from_messages(
            [
                ("system", settings.condense_system_prompt),
                MessagesPlaceholder("history"),
                ("human", "{question}"),
            ]
        )

        chain = condense_prompt | self.llm
        msg = self._call_with_retry(
            lambda: chain.invoke({"history": lc_history, "question": question})
        )
        rewritten = self._extract_text(getattr(msg, "content", msg)).strip()
        return rewritten or question

    def _retrieve_context(
        self,
        search_query: str,
        top_k: int = settings.default_top_k,
    ) -> Tuple[str, List[SourceReference]]:
        if not self.vector_store:
            raise RuntimeError("Vector store is not initialized. Upload and embed datasets first.")

        results = self._call_with_retry(
            lambda: self.vector_store.similarity_search_with_score(search_query, k=top_k)
        )

        context_blocks: List[str] = []
        references: List[SourceReference] = []

        for idx, (doc, l2_distance) in enumerate(results, start=1):
            source = doc.metadata.get("source", "Unknown file")
            raw_page = doc.metadata.get("page")
            page_num = int(raw_page) + 1 if isinstance(raw_page, int) else None

            cosine_sim = max(0.0, min(1.0, 1.0 - (float(l2_distance) / 2.0)))
            relevance_pct = round(cosine_sim * 100.0, 1)

            location_label = f"{source}, Page {page_num}" if page_num else source
            context_blocks.append(f"[Source {idx}: {location_label}]\n{doc.page_content.strip()}")

            excerpt = doc.page_content.strip()
            if len(excerpt) > settings.excerpt_max_chars:
                excerpt = excerpt[: settings.excerpt_max_chars].rstrip() + "..."

            references.append(
                SourceReference(
                    source=source,
                    page=page_num,
                    relevance_pct=relevance_pct,
                    excerpt=excerpt,
                )
            )

        return "\n\n---\n\n".join(context_blocks), references

    def _prepare_qa(
        self,
        question: str,
        chat_history: List[Dict[str, str]],
        top_k: int,
        enable_query_rewriting: bool,
    ) -> Tuple[object, Dict, List[SourceReference]]:
        search_query = (
            self._rewrite_query(question, chat_history)
            if enable_query_rewriting
            else question
        )
        context_text, sources = self._retrieve_context(search_query, top_k=top_k)
        lc_history = self._build_lc_history(chat_history)

        qa_prompt = ChatPromptTemplate.from_messages(
            [
                ("system", settings.qa_system_prompt),
                MessagesPlaceholder("history"),
                ("human", "{question}"),
            ]
        )

        chain = qa_prompt | self.llm
        payload = {
            "context": context_text,
            "history": lc_history,
            "question": question,
        }
        return chain, payload, sources

    def query(
        self,
        question: str,
        chat_history: List[Dict[str, str]],
        top_k: int = settings.default_top_k,
        enable_query_rewriting: bool = settings.default_query_rewriting,
    ) -> Tuple[str, List[SourceReference]]:
        """Retrieve relevant chunks and generate a complete response with retry protection."""
        chain, payload, sources = self._prepare_qa(
            question=question,
            chat_history=chat_history,
            top_k=top_k,
            enable_query_rewriting=enable_query_rewriting,
        )
        response_msg = self._call_with_retry(lambda: chain.invoke(payload))
        answer_text = self._extract_text(getattr(response_msg, "content", response_msg)).strip()
        if not answer_text:
            raise RuntimeError("The model returned an empty response. Please try again.")
        return answer_text, sources

    def query_stream(
        self,
        question: str,
        chat_history: List[Dict[str, str]],
        top_k: int = settings.default_top_k,
        enable_query_rewriting: bool = settings.default_query_rewriting,
    ) -> Tuple[Generator[str, None, None], List[SourceReference]]:
        """Stream response tokens with automatic fallback to non-streaming invoke on drops."""
        chain, payload, sources = self._prepare_qa(
            question=question,
            chat_history=chat_history,
            top_k=top_k,
            enable_query_rewriting=enable_query_rewriting,
        )

        def token_generator() -> Generator[str, None, None]:
            yielded_any = False
            try:
                for chunk in chain.stream(payload):
                    text = self._extract_text(getattr(chunk, "content", chunk))
                    if text:
                        yielded_any = True
                        yield text
            except Exception as exc:
                if yielded_any or not self._is_connection_error(exc):
                    raise

            if not yielded_any:
                fallback_msg = self._call_with_retry(lambda: chain.invoke(payload))
                fallback_text = self._extract_text(
                    getattr(fallback_msg, "content", fallback_msg)
                ).strip()
                if not fallback_text:
                    raise RuntimeError("The model returned an empty response. Please try again.")
                yield fallback_text

        return token_generator(), sources