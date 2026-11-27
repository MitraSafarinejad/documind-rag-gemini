from __future__ import annotations

import html
import uuid
from datetime import datetime
from typing import Dict, List

import streamlit as st

from config import settings
from rag_engine import RAGEngine, SourceReference

# ----------------------------------------------------------------------
# Page Configuration & Refined Design System CSS
# ----------------------------------------------------------------------
st.set_page_config(
    page_title=settings.page_title,
    page_icon=":material/neurology:",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.html(
    """
    <style>
    /* Keep Streamlit top header clean and prevent top content clipping */
    header[data-testid="stHeader"] {
        background: transparent !important;
        backdrop-filter: none !important;
    }
    .stMainBlockContainer,
    .block-container {
        padding-top: 4.5rem !important;
        padding-bottom: 3rem !important;
        max-width: 1140px;
    }
    footer {
        visibility: hidden;
    }

    /* Automatic RTL/LTR text rendering for multilingual documents & prompts */
    [data-testid="stChatMessageContent"] p,
    [data-testid="stChatMessageContent"] li,
    .citation-body {
        unicode-bidi: plaintext;
    }

    /* Sidebar brand identity */
    .brand-row {
        display: flex;
        align-items: center;
        gap: 0.72rem;
        padding: 0.15rem 0 0.65rem 0;
    }
    .brand-mark {
        width: 36px;
        height: 36px;
        border-radius: 10px;
        background: linear-gradient(135deg, #6366F1 0%, #3B82F6 100%);
        color: #FFFFFF;
        display: flex;
        align-items: center;
        justify-content: center;
        font-weight: 800;
        font-size: 0.96rem;
        letter-spacing: -0.02em;
        box-shadow: 0 4px 14px rgba(99, 102, 241, 0.35);
        flex-shrink: 0;
    }
    .brand-name {
        font-size: 1.04rem;
        font-weight: 700;
        line-height: 1.2;
    }
    .brand-tag {
        font-size: 0.75rem;
        opacity: 0.64;
        margin-top: 2px;
    }

    /* Compact sidebar source list */
    .sidebar-file-item {
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 0.5rem;
        padding: 0.45rem 0.65rem;
        border-radius: 8px;
        background: rgba(148, 163, 184, 0.08);
        border: 1px solid rgba(148, 163, 184, 0.14);
        margin-bottom: 0.4rem;
        font-size: 0.8rem;
    }
    .sidebar-file-name {
        overflow: hidden;
        text-overflow: ellipsis;
        white-space: nowrap;
        font-weight: 500;
    }
    .sidebar-file-ext {
        font-size: 0.68rem;
        font-weight: 700;
        padding: 0.1rem 0.4rem;
        border-radius: 6px;
        background: rgba(99, 102, 241, 0.18);
        color: #A5B4FC;
        flex-shrink: 0;
    }

    /* Setup flow header & sleek inline progress pills */
    .setup-header {
        text-align: center;
        margin-bottom: 1.5rem;
    }
    .setup-kicker {
        display: inline-flex;
        align-items: center;
        gap: 0.45rem;
        font-size: 0.76rem;
        font-weight: 600;
        letter-spacing: 0.04em;
        text-transform: uppercase;
        color: #A5B4FC;
        background: rgba(99, 102, 241, 0.12);
        border: 1px solid rgba(99, 102, 241, 0.28);
        padding: 0.25rem 0.75rem;
        border-radius: 999px;
        margin-bottom: 0.8rem;
    }
    .setup-title {
        font-size: 1.85rem;
        font-weight: 750;
        letter-spacing: -0.025em;
        line-height: 1.25;
        margin-bottom: 0.45rem;
    }
    .setup-subtitle {
        font-size: 0.95rem;
        opacity: 0.72;
        max-width: 560px;
        margin: 0 auto;
        line-height: 1.55;
    }

    .flow-steps {
        display: flex;
        align-items: center;
        justify-content: center;
        gap: 0.6rem;
        margin-top: 1.1rem;
        flex-wrap: wrap;
    }
    .flow-step {
        display: inline-flex;
        align-items: center;
        gap: 0.45rem;
        font-size: 0.82rem;
        padding: 0.32rem 0.72rem;
        border-radius: 999px;
        border: 1px solid rgba(148, 163, 184, 0.18);
        background: rgba(148, 163, 184, 0.05);
        opacity: 0.6;
    }
    .flow-step.active {
        opacity: 1;
        color: #C7D2FE;
        border-color: rgba(99, 102, 241, 0.45);
        background: rgba(99, 102, 241, 0.14);
        font-weight: 600;
    }
    .flow-step.done {
        opacity: 0.95;
        color: #6EE7B7;
        border-color: rgba(16, 185, 129, 0.35);
        background: rgba(16, 185, 129, 0.1);
        font-weight: 600;
    }
    .flow-arrow {
        opacity: 0.32;
        font-size: 0.85rem;
    }

    /* Uploaded file preview cards */
    .file-list-wrap {
        display: flex;
        flex-direction: column;
        gap: 0.45rem;
        margin: 0.75rem 0 1rem 0;
    }
    .file-card {
        display: flex;
        align-items: center;
        justify-content: space-between;
        padding: 0.65rem 0.9rem;
        border-radius: 10px;
        background: rgba(148, 163, 184, 0.06);
        border: 1px solid rgba(148, 163, 184, 0.16);
    }
    .file-card-left {
        display: flex;
        align-items: center;
        gap: 0.65rem;
        min-width: 0;
    }
    .file-badge {
        font-size: 0.7rem;
        font-weight: 700;
        padding: 0.22rem 0.48rem;
        border-radius: 6px;
        background: rgba(99, 102, 241, 0.18);
        color: #A5B4FC;
        letter-spacing: 0.03em;
        flex-shrink: 0;
    }
    .file-name {
        font-size: 0.88rem;
        font-weight: 500;
        overflow: hidden;
        text-overflow: ellipsis;
        white-space: nowrap;
    }
    .file-size {
        font-size: 0.78rem;
        opacity: 0.62;
        white-space: nowrap;
        margin-left: 0.75rem;
    }

    /* Ready confirmation card inside Chat empty state */
    .ready-pill-banner {
        display: flex;
        align-items: center;
        justify-content: space-between;
        flex-wrap: wrap;
        gap: 0.75rem;
        padding: 0.95rem 1.2rem;
        border-radius: 14px;
        background: linear-gradient(135deg, rgba(16, 185, 129, 0.13) 0%, rgba(16, 185, 129, 0.04) 100%);
        border: 1px solid rgba(16, 185, 129, 0.34);
        margin-bottom: 1.5rem;
    }
    .ready-pill-title {
        font-size: 0.95rem;
        font-weight: 700;
        color: #34D399;
    }
    .ready-pill-sub {
        font-size: 0.82rem;
        opacity: 0.78;
        margin-top: 2px;
    }
    .ready-metrics {
        display: flex;
        gap: 1.15rem;
        font-size: 0.8rem;
        opacity: 0.9;
    }
    .ready-metric-val {
        font-weight: 700;
        color: #F3F4F6;
    }

    /* Chat Empty State */
    .chat-welcome {
        text-align: center;
        padding: 1.4rem 1rem 1.2rem 1rem;
        max-width: 660px;
        margin: 0 auto;
    }
    .chat-welcome-title {
        font-size: 1.65rem;
        font-weight: 750;
        letter-spacing: -0.02em;
        margin-bottom: 0.35rem;
    }
    .chat-welcome-sub {
        font-size: 0.92rem;
        opacity: 0.72;
        line-height: 1.55;
    }

    /* Citation Cards */
    .citation-card {
        border: 1px solid rgba(148, 163, 184, 0.18);
        border-left: 3px solid #6366F1;
        background: rgba(148, 163, 184, 0.05);
        border-radius: 10px;
        padding: 0.8rem 0.95rem;
        margin-bottom: 0.6rem;
    }
    .citation-head {
        display: flex;
        justify-content: space-between;
        align-items: center;
        gap: 0.75rem;
        margin-bottom: 0.4rem;
        font-size: 0.83rem;
        font-weight: 600;
    }
    .citation-score {
        font-size: 0.74rem;
        font-weight: 700;
        padding: 0.14rem 0.52rem;
        border-radius: 999px;
        white-space: nowrap;
    }
    .score-high {
        background: rgba(16, 185, 129, 0.16);
        color: #34D399;
        border: 1px solid rgba(16, 185, 129, 0.35);
    }
    .score-mid {
        background: rgba(99, 102, 241, 0.16);
        color: #A5B4FC;
        border: 1px solid rgba(99, 102, 241, 0.35);
    }
    .score-low {
        background: rgba(245, 158, 11, 0.16);
        color: #FBBF24;
        border: 1px solid rgba(245, 158, 11, 0.35);
    }
    .citation-bar-track {
        height: 4px;
        width: 100%;
        background: rgba(148, 163, 184, 0.16);
        border-radius: 999px;
        overflow: hidden;
        margin-bottom: 0.5rem;
    }
    .citation-bar-fill {
        height: 100%;
        border-radius: 999px;
    }
    .citation-body {
        font-size: 0.84rem;
        line-height: 1.55;
        opacity: 0.86;
        white-space: pre-wrap;
        word-break: break-word;
    }
    .msg-meta {
        font-size: 0.74rem;
        opacity: 0.52;
        margin-top: 0.35rem;
    }
    </style>
    """
)


# ----------------------------------------------------------------------
# Session State & Persistence Helpers
# ----------------------------------------------------------------------
def _create_chat_session() -> str:
    session_id = str(uuid.uuid4())[:8]
    st.session_state.sessions[session_id] = {
        "title": "New conversation",
        "created_at": datetime.now().strftime("%H:%M"),
        "messages": [],
    }
    st.session_state.active_session_id = session_id
    return session_id


def try_autoload_saved_index() -> bool:
    """Automatically restore a previously saved FAISS index without re-embedding."""
    if st.session_state.is_ready or not st.session_state.api_key.strip():
        return False
    if not RAGEngine.has_saved_index(settings.index_dir):
        return False

    try:
        engine = RAGEngine.load_from_disk(
            api_key=st.session_state.api_key,
            chat_model=st.session_state.chat_model,
            temperature=st.session_state.temperature,
            index_dir=settings.index_dir,
        )
        st.session_state.rag_engine = engine
        st.session_state.is_ready = True
        st.session_state.just_indexed = True
        st.session_state.embedding_model = engine.stats.embedding_model
        st.session_state.chunk_size = engine.stats.chunk_size
        st.session_state.chunk_overlap = engine.stats.chunk_overlap
        st.session_state.view = "chat"
        return True
    except Exception as exc:
        st.session_state.autoload_warning = f"Could not restore saved index: {exc}"
        return False


def init_session_state() -> None:
    defaults = {
        "view": "setup",
        "rag_engine": None,
        "is_ready": False,
        "just_indexed": False,
        "sessions": {},
        "active_session_id": None,
        "api_key": settings.google_api_key,
        "chat_model": settings.default_chat_model,
        "embedding_model": settings.default_embedding_model,
        "chunk_size": settings.default_chunk_size,
        "chunk_overlap": settings.default_chunk_overlap,
        "top_k": settings.default_top_k,
        "temperature": settings.default_temperature,
        "stream_responses": settings.default_stream_responses,
        "enable_query_rewriting": settings.default_query_rewriting,
        "pending_prompt": None,
        "last_error": None,
        "autoload_checked": False,
        "autoload_warning": None,
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value

    if not st.session_state.sessions:
        _create_chat_session()
    elif st.session_state.active_session_id not in st.session_state.sessions:
        st.session_state.active_session_id = next(iter(st.session_state.sessions))

    if not st.session_state.autoload_checked:
        st.session_state.autoload_checked = True
        try_autoload_saved_index()


def get_active_session() -> Dict:
    return st.session_state.sessions[st.session_state.active_session_id]


def reset_knowledge_base() -> None:
    RAGEngine.delete_saved_index(settings.index_dir)
    st.session_state.rag_engine = None
    st.session_state.is_ready = False
    st.session_state.just_indexed = False
    st.session_state.sessions = {}
    _create_chat_session()
    st.session_state.pending_prompt = None
    st.session_state.last_error = None
    st.session_state.view = "setup"


def format_size(size_bytes: int) -> str:
    if size_bytes < 1024:
        return f"{size_bytes} B"
    if size_bytes < 1024 * 1024:
        return f"{size_bytes / 1024:.1f} KB"
    return f"{size_bytes / (1024 * 1024):.2f} MB"


def build_markdown_export(session_data: Dict, file_names: List[str]) -> str:
    lines = [
        f"# {settings.app_name} - Chat Export",
        f"- **Session:** {session_data['title']}",
        f"- **Datasets:** {', '.join(file_names)}",
        f"- **Exported:** {datetime.now().strftime('%Y-%m-%d %H:%M')}",
        "",
        "---",
        "",
    ]
    for msg in session_data["messages"]:
        role_label = "User" if msg["role"] == "user" else "Assistant"
        timestamp = msg.get("timestamp", "")
        lines.append(f"### {role_label} ({timestamp})")
        lines.append(msg["content"])
        if msg["role"] == "assistant" and msg.get("sources"):
            lines.append("")
            lines.append("**Sources:**")
            for idx, ref in enumerate(msg["sources"], start=1):
                page_txt = f", Page {ref.page}" if ref.page else ""
                lines.append(
                    f"- [Source {idx}] {ref.source}{page_txt} ({ref.relevance_pct}% match)"
                )
        lines.append("")
    return "\n".join(lines)


init_session_state()


# ----------------------------------------------------------------------
# Modals / Dialogs
# ----------------------------------------------------------------------
@st.dialog("Workspace settings", width="medium")
def settings_dialog() -> None:
    st.caption("Configure Google Gemini credentials, models, and network options.")

    api_key = st.text_input(
        "Google Gemini API key",
        value=st.session_state.api_key,
        type="password",
        placeholder="AIza...",
        help="Free key from aistudio.google.com or GOOGLE_API_KEY in .env",
    )

    col1, col2 = st.columns(2)
    with col1:
        chat_options = settings.get_chat_model_options()
        chat_model = st.selectbox(
            "Chat model",
            options=chat_options,
            index=chat_options.index(st.session_state.chat_model),
        )
    with col2:
        embedding_options = settings.get_embedding_model_options()
        embedding_model = st.selectbox(
            "Embedding model",
            options=embedding_options,
            index=embedding_options.index(st.session_state.embedding_model),
            disabled=st.session_state.is_ready,
            help="Reset the index to switch embedding models.",
        )

    st.divider()
    st.caption("RETRIEVAL & STABILITY")

    c1, c2 = st.columns(2)
    with c1:
        top_k = st.slider(
            "Retrieved chunks (Top-K)",
            min_value=settings.min_top_k,
            max_value=settings.max_top_k,
            value=st.session_state.top_k,
        )
        chunk_size = st.slider(
            "Chunk size (chars)",
            min_value=settings.min_chunk_size,
            max_value=settings.max_chunk_size,
            value=st.session_state.chunk_size,
            step=settings.chunk_size_step,
            disabled=st.session_state.is_ready,
        )
    with c2:
        temperature = st.slider(
            "Temperature",
            min_value=settings.min_temperature,
            max_value=settings.max_temperature,
            value=st.session_state.temperature,
            step=0.05,
        )
        max_allowed_overlap = min(
            settings.max_chunk_overlap,
            chunk_size - settings.chunk_overlap_step,
        )
        chunk_overlap = st.slider(
            "Chunk overlap (chars)",
            min_value=settings.min_chunk_overlap,
            max_value=max_allowed_overlap,
            value=min(st.session_state.chunk_overlap, max_allowed_overlap),
            step=settings.chunk_overlap_step,
            disabled=st.session_state.is_ready,
        )

    t1, t2 = st.columns(2)
    with t1:
        stream_responses = st.toggle(
            "Stream responses",
            value=st.session_state.stream_responses,
            help="Keep OFF for higher stability on Windows/VPN (avoids WinError 10054).",
        )
    with t2:
        enable_rewriting = st.toggle(
            "Follow-up query rewriting",
            value=st.session_state.enable_query_rewriting,
            help="Keep OFF to save 50% of chat API calls on free-tier keys.",
        )

    btn_cancel, btn_save = st.columns(2)
    with btn_cancel:
        if st.button("Cancel", width="stretch"):
            st.rerun()
    with btn_save:
        if st.button("Save changes", type="primary", icon=":material/check:", width="stretch"):
            st.session_state.api_key = api_key.strip()
            st.session_state.chat_model = chat_model
            st.session_state.embedding_model = embedding_model
            st.session_state.top_k = top_k
            st.session_state.temperature = temperature
            st.session_state.chunk_size = chunk_size
            st.session_state.chunk_overlap = chunk_overlap
            st.session_state.stream_responses = stream_responses
            st.session_state.enable_query_rewriting = enable_rewriting

            if st.session_state.rag_engine is not None:
                st.session_state.rag_engine.update_chat_model(
                    chat_model=chat_model,
                    temperature=temperature,
                    api_key=st.session_state.api_key,
                )
            else:
                try_autoload_saved_index()

            st.toast("Settings updated", icon=":material/check_circle:")
            st.rerun()


@st.dialog("Reset knowledge base")
def confirm_reset_dialog() -> None:
    st.write(
        "This will permanently delete the saved local FAISS index and clear all active chat threads. "
        "You will need to re-embed documents to query again."
    )
    col_cancel, col_confirm = st.columns(2)
    with col_cancel:
        if st.button("Cancel", width="stretch"):
            st.rerun()
    with col_confirm:
        if st.button("Delete index", type="primary", icon=":material/delete:", width="stretch"):
            reset_knowledge_base()
            st.rerun()


@st.dialog("Source evidence inspector", width="large")
def inspect_sources_dialog(sources: List[SourceReference]) -> None:
    st.caption(f"Inspecting {len(sources)} retrieved chunks ranked by vector similarity.")
    for idx, ref in enumerate(sources, start=1):
        _render_single_citation_card(idx, ref)


# ----------------------------------------------------------------------
# Reusable Visual Components
# ----------------------------------------------------------------------
def _render_single_citation_card(idx: int, ref: SourceReference) -> None:
    safe_source = html.escape(ref.source)
    safe_excerpt = html.escape(ref.excerpt)
    page_txt = f" · Page {ref.page}" if ref.page else ""

    if ref.relevance_pct >= 75:
        score_cls = "score-high"
        bar_color = "#10B981"
    elif ref.relevance_pct >= 50:
        score_cls = "score-mid"
        bar_color = "#6366F1"
    else:
        score_cls = "score-low"
        bar_color = "#F59E0B"

    fill_width = max(4.0, min(100.0, float(ref.relevance_pct)))

    st.html(
        f"""
        <div class="citation-card">
            <div class="citation-head">
                <span>[Source {idx}] {safe_source}{page_txt}</span>
                <span class="citation-score {score_cls}">{ref.relevance_pct}% match</span>
            </div>
            <div class="citation-bar-track">
                <div class="citation-bar-fill" style="width: {fill_width}%; background: {bar_color};"></div>
            </div>
            <div class="citation-body">{safe_excerpt}</div>
        </div>
        """
    )


def render_sources(sources: List[SourceReference]) -> None:
    if not sources:
        return
    avg_match = round(sum(s.relevance_pct for s in sources) / len(sources), 1)
    with st.expander(
        f"Verified sources ({len(sources)} chunks · avg {avg_match}% match)",
        expanded=False,
        icon=":material/fact_check:",
    ):
        for idx, ref in enumerate(sources, start=1):
            _render_single_citation_card(idx, ref)


# ----------------------------------------------------------------------
# Streamlined Sidebar
# ----------------------------------------------------------------------
def render_sidebar() -> None:
    with st.sidebar:
        st.html(
            f"""
            <div class="brand-row">
                <div class="brand-mark">DM</div>
                <div>
                    <div class="brand-name">{html.escape(settings.app_name)}</div>
                    <div class="brand-tag">{html.escape(settings.app_subtitle)}</div>
                </div>
            </div>
            """
        )

        if st.session_state.api_key.strip():
            st.badge("Gemini connected", icon=":material/verified:", color="green")
        else:
            st.badge("API key required", icon=":material/key:", color="orange")

        st.divider()

        # Active Knowledge Base Panel
        st.caption("KNOWLEDGE BASE")
        if st.session_state.is_ready and st.session_state.rag_engine:
            stats = st.session_state.rag_engine.stats
            file_items_html = []
            for name in stats.file_names:
                ext = name.rsplit(".", 1)[-1].upper() if "." in name else "FILE"
                file_items_html.append(
                    f'<div class="sidebar-file-item">'
                    f'<span class="sidebar-file-name" title="{html.escape(name)}">{html.escape(name)}</span>'
                    f'<span class="sidebar-file-ext">{html.escape(ext)}</span>'
                    f"</div>"
                )
            st.html("".join(file_items_html))
            st.caption(f"{stats.total_chunks} chunks · Saved locally")

            kb_col1, kb_col2 = st.columns(2)
            with kb_col1:
                if st.button(
                    "Replace",
                    icon=":material/upload_file:",
                    width="stretch",
                    help="Upload a new set of documents",
                ):
                    st.session_state.view = "setup"
                    st.rerun()
            with kb_col2:
                if st.button(
                    "Reset",
                    icon=":material/delete_outline:",
                    width="stretch",
                    help="Delete saved index and clear chats",
                ):
                    confirm_reset_dialog()
        else:
            st.caption("No datasets indexed yet. Upload files on the main canvas to get started.")

        # Conversations Panel
        if st.session_state.is_ready:
            st.divider()
            c_head, c_new = st.columns([2.8, 1.6], vertical_alignment="center")
            with c_head:
                st.caption("CONVERSATIONS")
            with c_new:
                if st.button(
                    "New",
                    icon=":material/add:",
                    width="stretch",
                    help="Start a new chat thread",
                ):
                    _create_chat_session()
                    st.session_state.last_error = None
                    st.session_state.view = "chat"
                    st.rerun()

            for sid, sdata in list(st.session_state.sessions.items())[::-1]:
                is_current = (
                    sid == st.session_state.active_session_id
                    and st.session_state.view == "chat"
                )
                label = sdata["title"]
                if len(label) > 25:
                    label = label[:25].rstrip() + "..."
                if st.button(
                    label,
                    key=f"thread_{sid}",
                    icon=":material/chat_bubble_outline:",
                    width="stretch",
                    type="primary" if is_current else "secondary",
                ):
                    st.session_state.active_session_id = sid
                    st.session_state.last_error = None
                    st.session_state.view = "chat"
                    st.rerun()

        st.divider()
        st.caption(f"Model: `{st.session_state.chat_model}`")
        if st.button(
            "Settings & API key",
            icon=":material/settings:",
            width="stretch",
        ):
            settings_dialog()


# ----------------------------------------------------------------------
# View 1: Centered Onboarding & Upload Flow
# ----------------------------------------------------------------------
def render_setup_view() -> None:
    _, center, _ = st.columns([0.85, 6.3, 0.85])

    with center:
        if st.session_state.autoload_warning:
            st.warning(st.session_state.autoload_warning)
            st.session_state.autoload_warning = None

        if st.session_state.is_ready:
            back_col, _ = st.columns([1.8, 4.5])
            with back_col:
                if st.button(
                    "Back to active chat",
                    icon=":material/arrow_back:",
                    width="stretch",
                ):
                    st.session_state.view = "chat"
                    st.rerun()

        has_key = bool(st.session_state.api_key.strip())
        step1_cls = "flow-step active" if has_key else "flow-step"
        step2_cls = "flow-step"
        step3_cls = "flow-step done" if st.session_state.is_ready else "flow-step"

        st.html(
            f"""
            <div class="setup-header">
                <div class="setup-kicker">Private RAG Workspace</div>
                <div class="setup-title">Turn your documents into an AI assistant</div>
                <div class="setup-subtitle">
                    Drop your files below. Embeddings are saved locally on disk so you will not
                    need to re-upload after restarting the app.
                </div>
                <div class="flow-steps">
                    <span class="{step1_cls}">1. Upload files</span>
                    <span class="flow-arrow">&rarr;</span>
                    <span class="{step2_cls}">2. Auto-embed &amp; save</span>
                    <span class="flow-arrow">&rarr;</span>
                    <span class="{step3_cls}">3. Ask questions</span>
                </div>
            </div>
            """
        )

        if not has_key:
            with st.container(border=True):
                st.markdown("##### Connect Google Gemini API")
                st.caption(
                    "Paste your free API key from Google AI Studio to enable embeddings and chat."
                )
                key_col, save_col = st.columns([4, 1.3], vertical_alignment="bottom")
                with key_col:
                    inline_key = st.text_input(
                        "Gemini API key",
                        type="password",
                        placeholder="AIza...",
                        label_visibility="collapsed",
                    )
                with save_col:
                    if st.button("Connect", type="primary", icon=":material/link:", width="stretch"):
                        if inline_key.strip():
                            st.session_state.api_key = inline_key.strip()
                            loaded = try_autoload_saved_index()
                            if loaded:
                                st.toast(
                                    "Connected & restored saved knowledge base!",
                                    icon=":material/check_circle:",
                                )
                            else:
                                st.toast("Gemini API connected!", icon=":material/verified:")
                            st.rerun()
                        else:
                            st.error("Please enter a valid API key.")

        with st.container(border=True):
            uploaded_files = st.file_uploader(
                "Upload documents to build your knowledge base",
                type=settings.allowed_file_types,
                accept_multiple_files=True,
                help="Supports PDF, DOCX, TXT, Markdown, and CSV files.",
            )

            if uploaded_files:
                total_bytes = sum(f.size for f in uploaded_files)
                cards_html = []
                for f in uploaded_files:
                    ext = f.name.rsplit(".", 1)[-1].upper() if "." in f.name else "DOC"
                    cards_html.append(
                        f'<div class="file-card">'
                        f'  <div class="file-card-left">'
                        f'    <span class="file-badge">{html.escape(ext)}</span>'
                        f'    <span class="file-name">{html.escape(f.name)}</span>'
                        f"  </div>"
                        f'  <span class="file-size">{format_size(f.size)}</span>'
                        f"</div>"
                    )
                st.html(f'<div class="file-list-wrap">{"".join(cards_html)}</div>')

                with st.expander(
                    f"Indexing options ({st.session_state.embedding_model} · "
                    f"{st.session_state.chunk_size} chars)",
                    icon=":material/tune:",
                ):
                    opt1, opt2, opt3 = st.columns(3)
                    with opt1:
                        emb_opts = settings.get_embedding_model_options()
                        st.session_state.embedding_model = st.selectbox(
                            "Embedding model",
                            options=emb_opts,
                            index=emb_opts.index(st.session_state.embedding_model),
                            key="inline_embedding_model",
                        )
                    with opt2:
                        st.session_state.chunk_size = st.slider(
                            "Chunk size",
                            min_value=settings.min_chunk_size,
                            max_value=settings.max_chunk_size,
                            value=st.session_state.chunk_size,
                            step=settings.chunk_size_step,
                            key="inline_chunk_size",
                        )
                    with opt3:
                        max_ov = min(
                            settings.max_chunk_overlap,
                            st.session_state.chunk_size - settings.chunk_overlap_step,
                        )
                        st.session_state.chunk_overlap = st.slider(
                            "Chunk overlap",
                            min_value=settings.min_chunk_overlap,
                            max_value=max_ov,
                            value=min(st.session_state.chunk_overlap, max_ov),
                            step=settings.chunk_overlap_step,
                            key="inline_chunk_overlap",
                        )

                meta_col, cta_col = st.columns([2.2, 2.0], vertical_alignment="center")
                with meta_col:
                    st.caption(
                        f"**{len(uploaded_files)} file(s)** selected · Total {format_size(total_bytes)}"
                    )
                with cta_col:
                    build_clicked = st.button(
                        "Build knowledge base & chat",
                        type="primary",
                        icon=":material/auto_awesome:",
                        width="stretch",
                        disabled=not bool(st.session_state.api_key.strip()),
                    )

                if build_clicked:
                    payload = [(f.name, f.getvalue()) for f in uploaded_files]
                    progress_bar = st.progress(0, text="Preparing Gemini embedding pipeline...")

                    try:
                        engine = RAGEngine(
                            api_key=st.session_state.api_key,
                            chat_model=st.session_state.chat_model,
                            embedding_model=st.session_state.embedding_model,
                            temperature=st.session_state.temperature,
                        )

                        with st.status(
                            "Indexing your documents with Google Gemini...",
                            expanded=True,
                        ) as status:

                            def on_stage(message: str) -> None:
                                st.write(f"- {message}")

                            def on_progress(done: int, total: int) -> None:
                                pct = int((done / total) * 100)
                                progress_bar.progress(
                                    pct, text=f"Embedding chunks: {done}/{total} ({pct}%)"
                                )

                            engine.ingest_and_embed(
                                uploaded_files=payload,
                                chunk_size=st.session_state.chunk_size,
                                chunk_overlap=st.session_state.chunk_overlap,
                                batch_size=settings.embedding_batch_size,
                                batch_delay=settings.embedding_batch_delay,
                                save_dir=settings.index_dir,
                                on_stage=on_stage,
                                on_progress=on_progress,
                            )
                            status.update(
                                label="Indexing complete - Saved locally & launching chat...",
                                state="complete",
                                expanded=False,
                            )

                        st.session_state.rag_engine = engine
                        st.session_state.is_ready = True
                        st.session_state.just_indexed = True
                        st.session_state.last_error = None
                        st.session_state.sessions = {}
                        _create_chat_session()
                        st.session_state.view = "chat"
                        st.toast("Knowledge base saved and ready!", icon=":material/check_circle:")
                        st.rerun()

                    except Exception as exc:
                        progress_bar.empty()
                        st.error(f"Indexing failed: {exc}")


# ----------------------------------------------------------------------
# View 2: Focused Chat Workspace
# ----------------------------------------------------------------------
def render_chat_view() -> None:
    if not st.session_state.is_ready or not st.session_state.rag_engine:
        st.session_state.view = "setup"
        st.rerun()

    engine: RAGEngine = st.session_state.rag_engine
    stats = engine.stats
    session_data = get_active_session()
    messages: List[Dict] = session_data["messages"]

    # Clean Top Workspace Toolbar
    bar_title, bar_tune, bar_export, bar_clear = st.columns(
        [4.5, 1.2, 1.2, 1.1], vertical_alignment="center"
    )
    with bar_title:
        st.subheader(session_data["title"], anchor=False)
        st.caption(
            f"{len(stats.file_names)} source(s) · {stats.total_chunks} chunks · "
            f"{st.session_state.chat_model} · Top-{st.session_state.top_k}"
        )

    with bar_tune:
        with st.popover("Tune", icon=":material/tune:", width="stretch"):
            chat_options = settings.get_chat_model_options()
            new_model = st.selectbox(
                "Chat model",
                options=chat_options,
                index=chat_options.index(st.session_state.chat_model),
                key="popover_chat_model",
            )
            new_top_k = st.slider(
                "Top-K chunks",
                min_value=settings.min_top_k,
                max_value=settings.max_top_k,
                value=st.session_state.top_k,
                key="popover_top_k",
            )
            new_temp = st.slider(
                "Temperature",
                min_value=settings.min_temperature,
                max_value=settings.max_temperature,
                value=st.session_state.temperature,
                step=0.05,
                key="popover_temp",
            )
            new_stream = st.toggle(
                "Stream responses",
                value=st.session_state.stream_responses,
                key="popover_stream",
            )
            if (
                new_model != st.session_state.chat_model
                or new_top_k != st.session_state.top_k
                or new_temp != st.session_state.temperature
                or new_stream != st.session_state.stream_responses
            ):
                st.session_state.chat_model = new_model
                st.session_state.top_k = new_top_k
                st.session_state.temperature = new_temp
                st.session_state.stream_responses = new_stream
                engine.update_chat_model(chat_model=new_model, temperature=new_temp)
                st.toast("Model settings updated", icon=":material/tune:")

    with bar_export:
        export_md = build_markdown_export(session_data, stats.file_names)
        st.download_button(
            "Export",
            data=export_md,
            file_name=f"rag-chat-{st.session_state.active_session_id}.md",
            mime="text/markdown",
            icon=":material/download:",
            disabled=not messages,
            width="stretch",
        )

    with bar_clear:
        if st.button(
            "Clear",
            icon=":material/delete_sweep:",
            disabled=not messages,
            width="stretch",
        ):
            session_data["messages"] = []
            session_data["title"] = "New conversation"
            st.session_state.last_error = None
            st.rerun()

    st.divider()

    # Empty State: Ready Confirmation + Starter Prompts
    empty_state = st.empty()
    if not messages and not st.session_state.last_error:
        with empty_state.container():
            if st.session_state.just_indexed:
                st.html(
                    f"""
                    <div class="ready-pill-banner">
                        <div>
                            <div class="ready-pill-title">Knowledge base ready for use</div>
                            <div class="ready-pill-sub">
                                Embedded with {html.escape(stats.embedding_model)} and saved locally in FAISS.
                            </div>
                        </div>
                        <div class="ready-metrics">
                            <span><span class="ready-metric-val">{len(stats.file_names)}</span> files</span>
                            <span><span class="ready-metric-val">{stats.total_documents}</span> pages/rows</span>
                            <span><span class="ready-metric-val">{stats.total_chunks}</span> chunks</span>
                        </div>
                    </div>
                    """
                )

            st.html(
                """
                <div class="chat-welcome">
                    <div class="chat-welcome-title">What would you like to know?</div>
                    <div class="chat-welcome-sub">
                        Answers are grounded strictly in your uploaded datasets and include verifiable
                        source citations with match scores.
                    </div>
                </div>
                """
            )

            starter_icons = [
                ":material/summarize:",
                ":material/analytics:",
                ":material/checklist:",
            ]
            cols = st.columns(len(settings.starter_prompts))
            for idx, (col, prompt_text) in enumerate(zip(cols, settings.starter_prompts)):
                icon = starter_icons[idx % len(starter_icons)]
                with col:
                    if st.button(
                        prompt_text,
                        key=f"starter_{idx}",
                        icon=icon,
                        width="stretch",
                    ):
                        st.session_state.pending_prompt = prompt_text
                        st.rerun()

    # Render Conversation History
    for msg_idx, msg in enumerate(messages):
        avatar = ":material/person:" if msg["role"] == "user" else ":material/auto_awesome:"
        with st.chat_message(msg["role"], avatar=avatar):
            st.markdown(msg["content"])

            if msg["role"] == "assistant":
                meta_parts = []
                if msg.get("model"):
                    meta_parts.append(msg["model"])
                if msg.get("timestamp"):
                    meta_parts.append(msg["timestamp"])
                if meta_parts:
                    st.html(
                        f'<div class="msg-meta">{html.escape(" · ".join(meta_parts))}</div>'
                    )

                if msg.get("sources"):
                    render_sources(msg["sources"])

                if msg_idx == len(messages) - 1:
                    act1, act2, _ = st.columns([1.2, 1.5, 4.3])
                    with act1:
                        if st.button(
                            "Regenerate",
                            key=f"regen_{msg_idx}",
                            icon=":material/refresh:",
                            width="stretch",
                        ):
                            messages.pop()
                            if messages and messages[-1]["role"] == "user":
                                last_user = messages.pop()
                                st.session_state.pending_prompt = last_user["content"]
                                st.rerun()
                    with act2:
                        if msg.get("sources") and st.button(
                            "Inspect sources",
                            key=f"inspect_{msg_idx}",
                            icon=":material/pageview:",
                            width="stretch",
                        ):
                            inspect_sources_dialog(msg["sources"])

    # Clean Error Recovery Banner (prevents duplicate user bubbles on failed turns)
    if st.session_state.last_error:
        err_info = st.session_state.last_error
        with st.container(border=True):
            st.error(f"Could not generate a response: {err_info['error']}")
            if "10054" in err_info["error"] or "connection" in err_info["error"].lower():
                st.caption(
                    "Network drop detected (WinError 10054). Switch your VPN server, enable TUN mode, "
                    "or set HTTP_PROXY / HTTPS_PROXY in the terminal before retrying."
                )
            st.caption(f"Failed question: \"{err_info['prompt']}\"")
            r1, r2, _ = st.columns([1.4, 1.1, 4.5])
            with r1:
                if st.button("Retry question", type="primary", icon=":material/refresh:", width="stretch"):
                    st.session_state.pending_prompt = err_info["prompt"]
                    st.session_state.last_error = None
                    st.rerun()
            with r2:
                if st.button("Dismiss", icon=":material/close:", width="stretch"):
                    st.session_state.last_error = None
                    st.rerun()

    # Chat Input
    prompt = st.chat_input("Ask a question based on your uploaded datasets...")
    if not prompt and st.session_state.pending_prompt:
        prompt = st.session_state.pending_prompt
        st.session_state.pending_prompt = None

    if prompt:
        empty_state.empty()
        st.session_state.last_error = None
        st.session_state.just_indexed = False
        now_str = datetime.now().strftime("%H:%M")

        history_for_rag: List[Dict[str, str]] = [
            {"role": m["role"], "content": m["content"]} for m in messages
        ]

        with st.chat_message("user", avatar=":material/person:"):
            st.markdown(prompt)

        with st.chat_message("assistant", avatar=":material/auto_awesome:"):
            try:
                if st.session_state.stream_responses:
                    with st.status("Searching your knowledge base...", expanded=False) as status:
                        stream_gen, sources = engine.query_stream(
                            question=prompt,
                            chat_history=history_for_rag,
                            top_k=st.session_state.top_k,
                            enable_query_rewriting=st.session_state.enable_query_rewriting,
                        )
                        status.update(
                            label=f"Found {len(sources)} relevant excerpts",
                            state="complete",
                            expanded=False,
                        )
                    full_response = st.write_stream(stream_gen)
                else:
                    with st.status("Searching & generating grounded answer...", expanded=False) as status:
                        full_response, sources = engine.query(
                            question=prompt,
                            chat_history=history_for_rag,
                            top_k=st.session_state.top_k,
                            enable_query_rewriting=st.session_state.enable_query_rewriting,
                        )
                        status.update(
                            label=f"Answer ready ({len(sources)} sources cited)",
                            state="complete",
                            expanded=False,
                        )
                    st.markdown(full_response)

                if not messages:
                    clean_title = " ".join(prompt.strip().split())
                    session_data["title"] = (
                        clean_title[:42].rstrip() + "..."
                        if len(clean_title) > 42
                        else clean_title
                    )

                messages.append({"role": "user", "content": prompt, "timestamp": now_str})
                messages.append(
                    {
                        "role": "assistant",
                        "content": full_response,
                        "sources": sources,
                        "model": st.session_state.chat_model,
                        "timestamp": datetime.now().strftime("%H:%M"),
                    }
                )
                st.rerun()

            except Exception as exc:
                st.session_state.last_error = {
                    "prompt": prompt,
                    "error": str(exc),
                }
                st.rerun()


# ----------------------------------------------------------------------
# Main Router
# ----------------------------------------------------------------------
render_sidebar()

if st.session_state.view == "chat" and st.session_state.is_ready:
    render_chat_view()
else:
    render_setup_view()