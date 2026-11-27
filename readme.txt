# 🧠 DocuMind RAG — Private AI Knowledge Assistant

A production-ready Retrieval-Augmented Generation (RAG) web application built with **Streamlit**, **LangChain (LCEL)**, **FAISS**, and **Google Gemini API**. Upload your documents once, index them locally into a persistent FAISS vector store, and query your data through a modern chat interface with verifiable inline source citations.

---

## ✨ Key Features

- **Frictionless End-to-End Workflow:** Upload documents, automatically chunk and embed them with Google Gemini, and transition directly into the chat workspace.
- **Persistent Local Vector Index:** Saves the FAISS index and metadata locally (`faiss_index/`), automatically restoring your knowledge base on startup without re-uploading or re-spending embedding quota.
- **Multi-Format Document Ingestion:** Supports **PDF**, **DOCX**, **TXT**, **Markdown (`.md`)**, and **CSV** files.
- **Grounded Answers & Verifiable Citations:** Strictly anchors responses to retrieved chunks with inline `[Source X]` references, page numbers, similarity match bars, and a full **Source Evidence Inspector** modal.
- **Multi-Session Chat & Export:** Run multiple isolated conversation threads over the same knowledge base, regenerate responses, and export any conversation with citations as Markdown (`.md`).
- **Network & Free-Tier Resilience:** Includes batched embeddings with configurable delays, exponential backoff for rate limits (`429`), retry logic for transient disconnects (e.g., `WinError 10054`), and optional non-streaming / query-rewriting toggles to conserve API quota.
- **Multilingual & RTL/LTR Ready:** Automatic bidirectional text rendering (`unicode-bidi: plaintext`) for English, Persian, and mixed-language documents and prompts.
- **Centralized Configuration:** All models, chunking settings, prompts, and UI parameters are managed cleanly through `config.py` and `.env`.

---

## 🛠️ Tech Stack

- **Frontend / UI:** Streamlit (custom dark theme via `.streamlit/config.toml`)
- **Orchestration:** LangChain Core & LCEL (`langchain-core`, `langchain-community`, `langchain-text-splitters`)
- **LLM & Embeddings:** Google Gemini API (`gemini-3.6-flash`, `gemini-embedding-2` / `gemini-embedding-001`) via `langchain-google-genai`
- **Vector Store:** FAISS (`faiss-cpu`) with L2-normalized cosine similarity scoring
- **Document Loaders:** `pypdf`, `docx2txt`, `TextLoader`, `CSVLoader`

---

## 📁 Project Structure

```text
rag-ai-assistant/
├── .streamlit/
│   └── config.toml        # Native Streamlit dark theme & UI radius configuration
├── faiss_index/           # Auto-generated local FAISS vector index & stats (gitignored)
├── .env                   # Local environment variables & API key (gitignored)
├── requirements.txt       # Python dependencies
├── config.py              # Centralized settings, model lists, and system prompts
├── rag_engine.py          # Document ingestion, batched embeddings, FAISS persistence & RAG logic
├── app.py                 # Multi-view Streamlit UI (Setup Workspace + Chat Workspace)
└── README.md
```

---

## 🚀 Getting Started

### 1. Prerequisites
- **Python 3.10+**
- A free **Google Gemini API key** from [Google AI Studio](https://aistudio.google.com/)

### 2. Clone & Create a Virtual Environment

```bash
git clone <your-repository-url>
cd rag-ai-assistant

python -m venv .venv
```

Activate the virtual environment:

- **Windows (PowerShell):**
  ```powershell
  .venv\Scripts\Activate.ps1
  ```
- **Windows (Command Prompt):**
  ```cmd
  .venv\Scripts\activate.bat
  ```
- **macOS / Linux:**
  ```bash
  source .venv/bin/activate
  ```

### 3. Install Dependencies

```bash
pip install --upgrade pip
pip install -r requirements.txt
```

### 4. Configure Environment Variables

Create a `.env` file in the project root:

```env
GOOGLE_API_KEY=AIza_your_api_key_here
CHAT_MODEL=gemini-3.6-flash
EMBEDDING_MODEL=gemini-embedding-2
CHUNK_SIZE=1000
CHUNK_OVERLAP=200
TOP_K=5
TEMPERATURE=0.2
EMBEDDING_BATCH_SIZE=20
EMBEDDING_BATCH_DELAY=1.0
INDEX_DIR=faiss_index
```

> **Note:** You can also enter or update your Gemini API key directly in the app's UI (`Settings & API key`) without creating a `.env` file.

### 5. Run the Application

```bash
streamlit run app.py
```

Open your browser at `http://localhost:8501`.

---

## ⚙️ Configuration Reference

All settings in `config.py` can be customized via `.env`:

| Variable | Default | Description |
| :--- | :--- | :--- |
| `GOOGLE_API_KEY` | `""` | Google AI Studio API key for Gemini chat and embeddings |
| `CHAT_MODEL` | `gemini-3.6-flash` | Gemini model used for grounded question answering |
| `EMBEDDING_MODEL` | `gemini-embedding-2` | Gemini model used for document and query embeddings |
| `CHUNK_SIZE` | `1000` | Maximum characters per document chunk |
| `CHUNK_OVERLAP` | `200` | Character overlap between adjacent chunks |
| `TOP_K` | `5` | Number of most relevant chunks retrieved per query |
| `TEMPERATURE` | `0.2` | Generation randomness (`0.0` = strictly deterministic) |
| `EMBEDDING_BATCH_SIZE` | `20` | Number of chunks embedded per API batch |
| `EMBEDDING_BATCH_DELAY` | `1.0` | Delay in seconds between embedding batches (prevents rate limits) |
| `INDEX_DIR` | `faiss_index` | Local directory for persisting the FAISS vector index |
| `STREAM_RESPONSES` | `false` | Toggle response streaming (`false` is more resilient on VPN/Windows) |
| `ENABLE_QUERY_REWRITING` | `false` | Rewrite follow-up questions before search (`false` saves 50% of chat calls) |

---

## 💬 Usage Workflow

1. **Upload Datasets:** Drag and drop one or more supported files (`PDF`, `DOCX`, `TXT`, `MD`, `CSV`) on the setup screen.
2. **Build Knowledge Base:** Adjust optional chunking or embedding settings if needed, then click **Build knowledge base & chat**.
3. **Ask Questions:** Once indexing finishes, the app automatically opens the chat workspace and persists the index to disk.
4. **Verify Sources & Tune Live:**
   - Expand **Verified sources** under any answer or click **Inspect sources** to view exact excerpts and cosine similarity scores.
   - Click **Tune** in the top toolbar to adjust `Top-K`, `Temperature`, or streaming in real time without re-embedding.
   - Use **Export** to download the full conversation and citations as Markdown.
5. **Reuse Across Restarts:** The next time you run `streamlit run app.py`, your saved index loads automatically. Use **Replace** or **Reset** in the sidebar to index new documents.

---

## 🔧 Troubleshooting

- **Rate Limit Errors (`429 / RESOURCE_EXHAUSTED`):** Increase `EMBEDDING_BATCH_DELAY` (e.g., `2.0`) or reduce `EMBEDDING_BATCH_SIZE` in `.env`. Keep `ENABLE_QUERY_REWRITING=false` to minimize API calls per question.
- **Connection Reset on Windows (`WinError 10054`):** Keep `Stream responses` disabled in **Settings & API key**. If using a proxy or VPN, enable TUN mode or export your local proxy in the terminal before launching:
  ```powershell
  $env:HTTP_PROXY="[http://127.0.0.1:10809](http://127.0.0.1:10809)"
  $env:HTTPS_PROXY="[http://127.0.0.1:10809](http://127.0.0.1:10809)"
  streamlit run app.py
  ```
- **Model Not Found (`404 NOT_FOUND`):** Verify that `CHAT_MODEL` in `.env` and `available_chat_models` in `config.py` match a currently active model name (e.g., `gemini-3.6-flash`), then restart Streamlit.


## 📄 License

This project is released under the **MIT License**.