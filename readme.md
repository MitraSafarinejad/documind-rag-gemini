<div align="center">

# 🧠 DocuMind RAG

### Private AI Knowledge Assistant powered by Google Gemini & FAISS

[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![Streamlit](https://img.shields.io/badge/Streamlit-UI-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white)](https://streamlit.io/)
[![LangChain](https://img.shields.io/badge/LangChain-LCEL-1C3C3C?style=for-the-badge&logo=langchain&logoColor=white)](https://www.langchain.com/)
[![Google Gemini](https://img.shields.io/badge/Google%20Gemini-API-4285F4?style=for-the-badge&logo=googlegemini&logoColor=white)](https://aistudio.google.com/)
[![License: MIT](https://img.shields.io/badge/License-MIT-10B981?style=for-the-badge)](LICENSE)

*Upload your documents once, persist embeddings locally with FAISS, and chat with verifiable inline citations.*

[Features](#-key-features) • [Architecture](#-how-it-works) • [Quick Start](#-quick-start) • [Configuration](#%EF%B8%8F-configuration) • [Troubleshooting](#-troubleshooting)

</div>

---

## ✨ Key Features

| Feature | Description |
| :--- | :--- |
| 🚀 **Frictionless Workflow** | Upload documents, automatically chunk & embed with Google Gemini, and jump straight into the chat workspace. |
| 💾 **Persistent Local Index** | Saves the FAISS vector index and metadata to disk (`faiss_index/`), automatically restoring your knowledge base across restarts with zero re-embedding cost. |
| 📄 **Multi-Format Support** | Ingest **PDF**, **DOCX**, **TXT**, **Markdown (`.md`)**, and **CSV** files seamlessly. |
| 🔍 **Verifiable Citations** | Grounds every answer strictly in retrieved chunks with inline `[Source X]` citations, page numbers, match-score bars, and a full **Source Evidence Inspector** modal. |
| 💬 **Multi-Session & Export** | Run isolated chat threads on the same dataset, regenerate answers, and export full transcripts with sources to Markdown. |
| 🛡️ **Free-Tier & Network Resilience** | Built-in batched embeddings, rate-limit backoff (`429`), retry logic for transient disconnects (`WinError 10054`), and quota-saving toggles. |
| 🌐 **Multilingual & RTL/LTR Ready** | Automatic bidirectional text rendering (`unicode-bidi: plaintext`) for English, Persian, and mixed-language documents. |

---

## 🧭 How It Works

```mermaid
flowchart LR
    A[Upload Docs<br/>PDF / DOCX / MD / TXT / CSV] --> B[Recursive Chunking]
    B --> C[Gemini Embeddings<br/>gemini-embedding-2]
    C --> D[(Local FAISS Index<br/>Saved to Disk)]
    Q[User Question] --> E[Top-K Similarity Search]
    D --> E
    E --> F[Gemini Chat Model<br/>gemini-3.6-flash]
    F --> G[Grounded Answer +<br/>Inline Citations]
```

---

## 📁 Project Structure

```text
documind-rag-gemini/
├── .streamlit/
│   └── config.toml        # Native dark theme & UI styling
├── .env.example           # Environment variable template
├── .gitignore             # Excludes .env, .venv/, and faiss_index/
├── app.py                 # Streamlit multi-view UI (Setup + Chat)
├── config.py              # Centralized settings, models & system prompts
├── rag_engine.py          # Ingestion, batched embeddings, FAISS & RAG logic
├── requirements.txt       # Python dependencies
├── LICENSE                # MIT License
└── README.md
```

---

## 🚀 Quick Start

### 1. Clone the repository

```bash
git clone [https://github.com/MitraSafarinejad/documind-rag-gemini.git](https://github.com/MitraSafarinejad/documind-rag-gemini.git)
cd documind-rag-gemini
```

### 2. Create & activate a virtual environment

```bash
python -m venv .venv
```

* **Windows (PowerShell):** `.venv\Scripts\Activate.ps1`
* **Windows (CMD):** `.venv\Scripts\activate.bat`
* **macOS / Linux:** `source .venv/bin/activate`

### 3. Install dependencies

```bash
pip install --upgrade pip
pip install -r requirements.txt
```

### 4. Configure your API key

Copy `.env.example` to `.env` and add your free API key from [Google AI Studio](https://aistudio.google.com/):

```env
GOOGLE_API_KEY=your_google_gemini_api_key_here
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

> [!TIP]
> You can also skip creating `.env` and enter your Gemini API key directly inside the app via **Settings & API key**.

### 5. Launch the app

```bash
streamlit run app.py
```

Open `http://localhost:8501` in your browser.

---

## ⚙️ Configuration

All defaults in `config.py` can be overridden through `.env`:

| Variable | Default | Description |
| :--- | :--- | :--- |
| `GOOGLE_API_KEY` | `""` | Google AI Studio API key for Gemini chat & embeddings |
| `CHAT_MODEL` | `gemini-3.6-flash` | Gemini model used for grounded Q&A |
| `EMBEDDING_MODEL` | `gemini-embedding-2` | Gemini model used for document & query embeddings |
| `CHUNK_SIZE` | `1000` | Maximum characters per chunk |
| `CHUNK_OVERLAP` | `200` | Overlapping characters between consecutive chunks |
| `TOP_K` | `5` | Number of retrieved chunks per question |
| `TEMPERATURE` | `0.2` | Model creativity (`0.0` = strictly deterministic) |
| `EMBEDDING_BATCH_SIZE` | `20` | Chunks embedded per API batch |
| `EMBEDDING_BATCH_DELAY` | `1.0` | Seconds to wait between batches (free-tier protection) |
| `INDEX_DIR` | `faiss_index` | Local folder for persisting the FAISS index |
| `STREAM_RESPONSES` | `false` | Stream tokens live (`false` improves stability on Windows/VPN) |
| `ENABLE_QUERY_REWRITING` | `false` | Rewrite follow-up questions before retrieval (`false` cuts API calls in half) |

---

## 🔧 Troubleshooting

<details>
<summary><strong>429 / RESOURCE_EXHAUSTED (Rate Limit)</strong></summary>

Increase `EMBEDDING_BATCH_DELAY` (e.g. `2.0`) or lower `EMBEDDING_BATCH_SIZE` in `.env`. Keep `ENABLE_QUERY_REWRITING=false` to conserve free-tier quota.

</details>

<details>
<summary><strong>WinError 10054 (Connection forcibly closed on Windows)</strong></summary>

Keep **Stream responses** turned OFF in **Settings & API key**. If using a proxy or VPN, enable TUN mode or set your local proxy before starting Streamlit:

```powershell
$env:HTTP_PROXY="[http://127.0.0.1:10809](http://127.0.0.1:10809)"
$env:HTTPS_PROXY="[http://127.0.0.1:10809](http://127.0.0.1:10809)"
streamlit run app.py
```

</details>

<details>
<summary><strong>404 NOT_FOUND (Deprecated or invalid model name)</strong></summary>

Verify that `CHAT_MODEL` in `.env` and `available_chat_models` in `config.py` match an active Gemini model (e.g., `gemini-3.6-flash`), then restart Streamlit.

</details>

---

## 📄 License

Distributed under the **MIT License**. See [`LICENSE`](LICENSE) for more information.