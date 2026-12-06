<div align="center">

# Offline Conversational RAG System
### Privacy-First Local PDF Intelligence — From Minimal LCEL Sample to Multi-Session CLI & Modern Tkinter Desktop GUI

[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![PyTorch](https://img.shields.io/badge/PyTorch-CUDA%20%7C%20CPU-EE4C2C?style=for-the-badge&logo=pytorch&logoColor=white)](https://pytorch.org/)
[![LangChain](https://img.shields.io/badge/LangChain-RAG%20Pipeline-1C3C3C?style=for-the-badge&logo=langchain&logoColor=white)](https://www.langchain.com/)
[![ChromaDB](https://img.shields.io/badge/ChromaDB-Persistent%20Vectors-FF6B35?style=for-the-badge)](https://www.trychroma.com/)
[![Qwen2.5](https://img.shields.io/badge/LLM-Qwen2.5--1.5B--Instruct-6366F1?style=for-the-badge&logo=huggingface&logoColor=white)](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct)
[![Tkinter + Pillow](https://img.shields.io/badge/Desktop%20UI-Tkinter%20%2B%20Pillow-22D3EE?style=for-the-badge)](https://docs.python.org/3/library/tkinter.html)
[![Offline](https://img.shields.io/badge/Mode-100%25%20Offline-10B981?style=for-the-badge)]()

<p align="center">
  <img src="images/Screenshot_4.png" alt="Offline Conversational RAG Desktop GUI showing grounded Q&A with PDF page citations" width="88%" />
</p>

<p align="center">
  <em>100% local, zero-API-key Retrieval-Augmented Generation running on consumer hardware (6 GB VRAM GPU or CPU fallback) with persistent ChromaDB indexing, history-aware query reformulation, isolated multi-session memory, verbatim PDF source inspection, and Markdown transcript export.</em>
</p>

</div>

---

## Table of Contents

- [Project Evolution: From Baseline Sample to Advanced System](#project-evolution-from-baseline-sample-to-advanced-system)
  - [Stage 1 — Baseline Single-Turn RAG Sample (`offline_RAG_sample.py`)](#stage-1--baseline-single-turn-rag-sample-offline_rag_samplepy)
  - [Stage 2 — Stateful Conversational RAG Engine & CLI (`offline_conversational_rag_application.py`)](#stage-2--stateful-conversational-rag-engine--cli-offline_conversational_rag_applicationpy)
  - [Stage 3 — Asynchronous Dark-Mode Desktop GUI (`offline_conversational_rag_gui.py`)](#stage-3--asynchronous-dark-mode-desktop-gui-offline_conversational_rag_guipy)
  - [Stage-by-Stage Engineering Comparison](#stage-by-stage-engineering-comparison)
- [System Architecture](#system-architecture)
- [Visual Walkthrough & Feature Showcase](#visual-walkthrough--feature-showcase)
- [Repository Structure](#repository-structure)
- [Hardware & Software Prerequisites](#hardware--software-prerequisites)
- [Installation & One-Time Offline Setup](#installation--one-time-offline-setup)
- [Usage Guide (All 3 Stages)](#usage-guide-all-3-stages)
- [Configuration Reference](#configuration-reference)
- [Key Engineering Decisions](#key-engineering-decisions)

---

## Project Evolution: From Baseline Sample to Advanced System

This repository is structured as a **3-stage engineering progression**—starting from a minimal proof-of-concept RAG script and systematically resolving each architectural limitation to build a complete, persistent, multi-session desktop AI application.

### Stage 1 — Baseline Single-Turn RAG Sample (`offline_RAG_sample.py`)

The project begins with [`offline_RAG_sample.py`](offline_RAG_sample.py), a concise **98-line baseline** built with **LangChain Expression Language (LCEL)** to validate 100% offline PDF question answering on local hardware:

- **Strict Offline Lock:** Sets `os.environ["HF_HUB_OFFLINE"] = "1"` before loading Hugging Face components so startup never stalls on network requests.
- **Local LLM & Embeddings:** Loads `Qwen/Qwen2.5-1.5B-Instruct` via `HuggingFacePipeline` + `ChatHuggingFace` (`float16` on CUDA GPU, `float32` on CPU fallback, `do_sample=True`, `temperature=0.3`) alongside `sentence-transformers/all-mpnet-base-v2` (768-dim L2-normalized embeddings).
- **Document Pipeline:** Loads `doc.pdf` using `PyPDFLoader`, splits text with `RecursiveCharacterTextSplitter(chunk_size=700, chunk_overlap=100)`, indexes chunks into an **in-memory** Chroma vector store, and retrieves the top `k=3` chunks by cosine similarity.
- **LCEL Composition:** Strips chunk metadata with `format_docs()` and composes a clean single-turn pipe:
  ```python
  chain = (
      {"context": retriever | format_docs, "question": RunnablePassthrough()}
      | prompt
      | chat_model
      | output_parser
  )
  ```

#### Limitations Identified in Stage 1 (Why Stage 2 & Stage 3 Were Built)
1. **Stateless Execution:** No conversation history—pronoun-heavy follow-ups (e.g., *"How does its derivative term work?"*) fail during retrieval because prior turns are lost.
2. **In-Memory Re-Indexing:** Every run re-parses and re-embeds all PDF pages from scratch into RAM.
3. **Lost Source Metadata & Sampling Variance:** `format_docs()` discards PDF page numbers, and `do_sample=True` introduces minor wording variance across identical technical queries.
4. **Hardcoded Single Query:** Executes one static query (`"explain what is the PID mean?"`) and exits immediately.

---

### Stage 2 — Stateful Conversational RAG Engine & CLI (`offline_conversational_rag_application.py`)

Building directly on the Stage 1 foundation, [`offline_conversational_rag_application.py`](offline_conversational_rag_application.py) upgrades the pipeline into a **reusable, stateful, multi-session RAG backend** with an interactive CLI:

- **Persistent Disk-Backed ChromaDB (`./chroma_db`):** Resolves `doc.pdf` and `chroma_db/` relative to `BASE_DIR = Path(__file__).resolve().parent`. On first run, it embeds and persists the vector index to disk; on every subsequent startup, it loads the existing index straight from `./chroma_db` without re-embedding.
- **History-Aware Query Reformulation (`create_history_aware_retriever`):** Before searching ChromaDB, a contextualization prompt inspects `MessagesPlaceholder("chat_history")` and rewrites dependent follow-up questions into standalone search queries.
- **Source-Preserving Retrieval Chain (`create_stuff_documents_chain` + `create_retrieval_chain`):** Instead of flattening documents to raw strings, returns a structured dictionary containing both `response["answer"]` and the exact retrieved `Document` objects in `response["context"]` (preserving PDF filenames and page numbers).
- **Isolated Multi-Session Memory with Sliding-Window Trimming (`NUM_OF_MSG_STORE = 10`):** Wraps the RAG chain with `RunnableWithMessageHistory` backed by a per-session `store` (`InMemoryChatMessageHistory`). Each session automatically retains the latest **10 messages (5 Q&A turns)** to keep context focused and prevent unbounded KV-cache / VRAM growth.
- **Deterministic Grounded Decoding (`do_sample=False`):** Switches from stochastic sampling to greedy decoding for reproducible, factual, strictly context-grounded answers.
- **Modular Entry Point (`if __name__ == "__main__":`):** Runs an interactive multi-session terminal chat (`/session <id>`, `exit`/`quit`) when executed directly, while allowing Stage 3's GUI to import `conversational_rag_chain`, `store`, `get_session_history`, and `DEVICE` with **zero code duplication**.

---

### Stage 3 — Asynchronous Dark-Mode Desktop GUI (`offline_conversational_rag_gui.py`)

[`offline_conversational_rag_gui.py`](offline_conversational_rag_gui.py) wraps the untouched Stage 2 RAG engine in a responsive, modern dark-mode desktop application using **Tkinter** and **Pillow**:

- **Zero-Duplication Integration:** Dynamically imports `offline_conversational_rag_application` on startup inside a dedicated `daemon=True` worker thread—reusing the exact same persistent vector store, history-aware retriever, and session memory.
- **Non-Blocking Two-Queue Concurrency (`task_queue` & `answer_queue`):** Model loading (`"init"`) and RAG inference (`"query"`) run strictly on the background worker thread while the Tkinter main thread polls `answer_queue` every `50ms` via `root.after()`, keeping the window smooth and responsive at all times.
- **Modern Windows Desktop Styling:** Enables Windows Per-Monitor High-DPI awareness (`SetProcessDpiAwareness(1)`), native Windows 10/11 Dark Title Bar (`DwmSetWindowAttribute`), custom Pillow-rendered circular avatars and welcome banner (`images/`), scrollable `Canvas + Frame` chat bubbles, and a focus-reactive cyan input composer (`#22D3EE`).
- **Source Citations & PDF Chunk Inspector Modal:** Extracts 1-based page numbers from `response["context"]`, renders inline citation badges (e.g., `doc.pdf (p.5, p.6, p.8)`), opens a dark **`Retrieved PDF Sources`** modal showing verbatim retrieved chunks, and provides one-click **`Copy`** (`Copied ✓`).
- **Full Multi-Session Lifecycle & Markdown Export:** Create new sessions (`001`, `002`, `003`...), monitor live per-session message counts, switch sessions instantaneously, delete individual sessions (`✕` syncs both UI and `rag_backend.store`), clear chat history, and **`Export`** full transcripts with citations to `.md` or `.txt`.

---

### Stage-by-Stage Engineering Comparison

| Capability | Stage 1: `offline_RAG_sample.py` | Stage 2: `offline_conversational_rag_application.py` | Stage 3: `offline_conversational_rag_gui.py` |
|---|---|---|---|
| **Role** | Minimal LCEL proof-of-concept | Stateful conversational engine & CLI | Full asynchronous desktop GUI client |
| **Chain Architecture** | Single-turn LCEL pipe (`\|`) | `create_history_aware_retriever` + `create_retrieval_chain` | Imports Stage 2 engine directly (zero duplication) |
| **Vector Store** | In-memory Chroma (re-indexes every run) | Persistent disk Chroma (`./chroma_db`) | Persistent disk Chroma (`./chroma_db`) |
| **Conversation Memory** | None (stateless) | Multi-session `RunnableWithMessageHistory` (sliding window: 10 msgs) | Visual multi-session sidebar + live switching, clearing & deletion |
| **Decoding Strategy** | `do_sample=True`, `temperature=0.3` | `do_sample=False` (deterministic greedy) | `do_sample=False` (deterministic greedy) |
| **Source Citations** | Dropped via `format_docs()` | Preserved in `response["context"]` | Page badges (`p.5, p.6, p.8`) + verbatim **`View Sources`** modal |
| **Concurrency** | Blocking single execution | Synchronous CLI loop | Non-blocking worker thread + `task_queue` / `answer_queue` |
| **Utilities** | Console stdout | `/session <id>`, `exit`/`quit` | Copy to clipboard, Dark UI + Pillow avatars, `.md`/`.txt` Export |

---

## System Architecture

### 1. Persistent Indexing & History-Aware Conversational RAG Pipeline

```mermaid
flowchart LR
    subgraph Indexing["1. Persistent Indexing (Startup)"]
        PDF["doc.pdf (PyPDFLoader)"] --> Split["Chunking (700 chars / 100 overlap)"]
        Split --> Embed["all-mpnet-base-v2 Embeddings (768-dim)"]
        Embed --> Check{"chroma_db exists?"}
        Check -- "No (First Run)" --> Persist["Index and Persist to chroma_db"]
        Check -- "Yes (Fast Boot)" --> LoadDisk["Load Existing chroma_db from Disk"]
        Persist --> Chroma[("Chroma Vector Store")]
        LoadDisk --> Chroma
    end

    subgraph Query["2. History-Aware Conversational RAG Loop"]
        User["User Question + session_id"] --> Hist["History-Aware Retriever (Standalone Reformulation)"]
        Mem[("Session Store (Sliding Window: Last 10 Msgs)")] --> Hist
        Hist --> Ret["Top-k Similarity Search (k = 3)"]
        Chroma --> Ret
        Ret --> Prompt["ChatPromptTemplate (System + Context + History + Input)"]
        Mem --> Prompt
        Prompt --> LLM["ChatHuggingFace (Qwen2.5-1.5B-Instruct, Greedy)"]
        LLM --> Out["Structured Output (Answer + Context Docs)"]
        Out --> Mem
    end
```

### 2. Thread-Safe Desktop GUI Concurrency Model

```mermaid
sequenceDiagram
    participant UI as Tkinter Main Thread (GUI)
    participant TQ as task_queue
    participant WK as Background Worker Thread
    participant AQ as answer_queue
    participant RAG as Conversational RAG Engine

    UI->>TQ: Enqueue ("init",) at launch
    Note over UI: Window renders immediately (Loading state)
    TQ->>WK: Dequeue ("init",)
    WK->>RAG: Import backend, load Qwen2.5 + chroma_db
    WK->>AQ: Enqueue ("init_ok", DEVICE)
    AQ->>UI: poll_answer_queue (50ms) -> Enable Send, Ready (CUDA)

    UI->>TQ: Enqueue ("query", session_id, question)
    Note over UI: Display User bubble, status "Thinking...", lock Send
    TQ->>WK: Dequeue ("query", sid, question)
    WK->>RAG: conversational_rag_chain.invoke(input, session_id)
    RAG-->>WK: Return answer + retrieved PDF context chunks
    WK->>AQ: Enqueue ("query_ok", sid, answer, sources)
    AQ->>UI: Render Bot bubble + Page citations + Unlock Send
```

---

## Visual Walkthrough & Feature Showcase

### 1. Asynchronous Startup & Hardware Detection (CUDA / CPU)

The GUI launches immediately without freezing while PyTorch loads the local LLM and embeddings on a background thread. Once ready, the sidebar switches from **`Loading RAG Model...`** to **`Ready (CUDA)`** and unlocks the composer.

| Non-Blocking Startup (`Loading...`) | Model Ready on CUDA (`Send` Unlocked) |
| :---: | :---: |
| ![Startup Loading State](images/Screenshot_1.png) | ![Model Ready State](images/Screenshot_2.png) |
| *Window opens instantaneously with Welcome Banner while `worker_loop` initializes models in the background.* | *Sidebar confirms `Ready (CUDA)`, `Send` unlocks, and `RAG-BOT` greets the user.* |

---

### 2. Grounded Question Answering & Verifiable PDF Source Inspector

When a question is submitted, the UI immediately renders the user's bubble, highlights the composer border in cyan, and enters **`Thinking...`** mode (`Wait...`). Upon completion, the grounded response displays exact source page badges (`doc.pdf (p.5, p.6, p.8)`), a **`Copy`** button, and a **`View Sources`** modal exposing the verbatim ChromaDB excerpts used to synthesize the answer.

| Non-Blocking Inference (`Thinking...`) | Grounded Answer with Page Citations & Copy |
| :---: | :---: |
| ![Thinking State](images/Screenshot_3.png) | ![Grounded Answer with Citations](images/Screenshot_4.png) |
| *Background inference runs via `task_queue` while the UI stays responsive and prevents duplicate submissions.* | *Answer strictly grounded in `doc.pdf` with page citations (`p.5, p.6, p.8`), `View Sources`, and `Copy`.* |

<p align="center">
  <img src="images/Screenshot_5.png" alt="Retrieved PDF Sources modal showing verbatim chunks from doc.pdf" width="76%" />
</p>
<p align="center">
  <em>Clicking <strong>View Sources</strong> opens the dark-themed <strong>Retrieved PDF Sources</strong> modal displaying the exact 3 chunks and page numbers retrieved from ChromaDB.</em>
</p>

---

### 3. Isolated Multi-Session Memory Management

Each session created with **`New Session`** maintains its own independent conversation memory (`store[session_id]`) and message counter in the sidebar. Switching sessions seamlessly restores prior bubbles, while clicking **`✕`** removes a session from both the GUI and the backend memory store.

| Creating Isolated `Session : 002` | Independent Chat Inside `Session : 002` |
| :---: | :---: |
| ![New Isolated Session 002](images/Screenshot_6.png) | ![Independent Chat in Session 002](images/Screenshot_7.png) |
| *`Session : 001 (2)` stays preserved while `Session : 002 (0)` opens cleanly with isolated memory.* | *Conversation in `Session : 002 (2)` stays completely separate from Session `001`'s IoT context.* |

<p align="center">
  <img src="images/Screenshot_8.png" alt="Multi-session sidebar showing Session 001, 002, and 003 with message counters and delete buttons" width="76%" />
</p>
<p align="center">
  <em>Scaling across multiple concurrent sessions (<code>Session : 001</code>, <code>002</code>, <code>003</code>) with live message counts, instant switching, and per-session <code>✕</code> deletion.</em>
</p>

---

### 4. Exporting Session Transcripts (`.md` / `.txt`)

Clicking **`Export`** opens the native Windows save dialog to export the active session as a cleanly formatted UTF-8 Markdown (`.md`) or plain-text (`.txt`) file—automatically preserving timestamps, speaker headers, and source page citations (`> Sources: doc.pdf (p.5, p.6, p.8)`).

<p align="center">
  <img src="images/Screenshot_9.png" alt="Export Conversation Windows dialog saving rag_session_001.md" width="76%" />
</p>
<p align="center">
  <em>Native Save dialog exporting Session <code>001</code> as <code>rag_session_001.md</code> with full answers and PDF page citations.</em>
</p>

---

## Repository Structure

```text
P3_Conversational_RAG/
├── offline_RAG_sample.py                     # Stage 1: Minimal single-turn LCEL RAG prototype
├── offline_conversational_rag_application.py # Stage 2: Persistent, history-aware multi-session RAG engine & CLI
├── offline_conversational_rag_gui.py         # Stage 3: Modern asynchronous Tkinter + Pillow desktop GUI
├── doc.pdf                                   # Knowledge-base PDF document (replace with any PDF)
├── chroma_db/                                # Auto-generated persistent ChromaDB vector index (gitignored)
├── images/                                   # GUI artwork (logo, bot/user avatars, banner) & walkthrough screenshots
│   ├── logo.jpg, bot.jpg, user.jpg, banner.jpg
│   └── Screenshot_1.png ... Screenshot_9.png
├── requirements.txt                          # Complete Python dependencies for all 3 stages
└── README.md                                 # Project documentation
```

---

## Hardware & Software Prerequisites

| Component | Recommended (CUDA GPU) | Minimum (CPU Fallback) |
|---|---|---|
| **Python** | 3.10 – 3.13 (with `tkinter` included) | 3.10 – 3.13 |
| **GPU** | NVIDIA GPU with >= 6 GB VRAM (~3.4 GB used in `float16`, tested on RTX 4050 Laptop 6 GB) | Not required (automatic `float32` CPU fallback) |
| **System RAM** | 16 GB | 8 – 16 GB |
| **Disk Space** | ~4 GB free for locally cached Hugging Face weights + `./chroma_db` | ~4 GB free |

---

## Installation & One-Time Offline Setup

### 1. Clone the repository
```bash
git clone <repo-url>
cd Conversational_RAG_Application
```

### 2. Create and activate a virtual environment

**Windows (PowerShell):**
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

**macOS / Linux:**
```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install PyTorch (GPU or CPU)

**NVIDIA GPU (CUDA) — recommended:**
Install the CUDA build of PyTorch matching your NVIDIA driver from [pytorch.org](https://pytorch.org/get-started/locally/) (e.g., CUDA 13.2):
```bash
pip install torch --index-url https://download.pytorch.org/whl/cu132
```

**CPU-only machines:**
Skip the CUDA command above; step 4 will install the default CPU build of PyTorch.

### 4. Install project dependencies
```bash
pip install -r requirements.txt
```
> **Linux Note:** Tkinter ships with Python on Windows and macOS. On Ubuntu/Debian, install `sudo apt install python3-tk` if Tkinter is not already present.

### 5. Pre-download Hugging Face models once (required for 100% offline mode)
All three scripts set `os.environ["HF_HUB_OFFLINE"] = "1"` so they never make network calls during execution. On a fresh machine, cache both models locally **once** while online:

```bash
python -c "from huggingface_hub import snapshot_download; snapshot_download('Qwen/Qwen2.5-1.5B-Instruct'); snapshot_download('sentence-transformers/all-mpnet-base-v2')"
```

After this one-time download (~3.5 GB total), disconnect from the internet and run the entire application completely offline.

---

## Usage Guide (All 3 Stages)

### Prepare Your Document
Place your target PDF in the project root as `doc.pdf` (replacing the included sample PDF).
> **Important:** Whenever you swap `doc.pdf` for a different PDF, delete the generated `chroma_db/` folder once so the vector store re-indexes your new document on the next run.

### Stage 3 — Launch the Desktop GUI (Recommended)
```bash
python offline_conversational_rag_gui.py
```
- Wait for the sidebar status to turn **`Ready (CUDA)`** (or **`Ready (CPU)`**).
- Ask multi-turn questions, click **`View Sources`** to audit retrieved PDF excerpts, create isolated chats with **`New Session`**, and export transcripts with **`Export`**.

### Stage 2 — Run the Conversational CLI
```bash
python offline_conversational_rag_application.py
```

| CLI Command | Action |
|---|---|
| `<your question>` | Ask a context-grounded question with conversation memory. |
| `/session <id>` | Switch to an existing session ID or create a new isolated session. |
| `/session` | Prompts you to enter a new session ID interactively. |
| `exit` or `quit` | Exit cleanly (`Ctrl+C` is also handled). |

```text
Running on: cuda
Active session: '001'. Type '/session <id>' to switch sessions, or 'exit'/'quit' to stop.
[001] You: What is a PID controller?
Bot: PID control stands for Proportional-Integral-Derivative control...

[001] You: Explain its derivative term in more detail.
Bot: The Derivative (D) term predicts future changes in the error based on how rapidly it is changing...

[001] You: /session study-notes
Switched to session: 'study-notes'

[study-notes] You: exit
```

### Stage 1 — Run the Baseline Single-Turn LCEL Sample
```bash
python offline_RAG_sample.py
```

---

## Configuration Reference

All pipeline parameters can be tuned directly at the top of [`offline_conversational_rag_application.py`](offline_conversational_rag_application.py):

| Parameter | Default | Purpose |
|---|---|---|
| `LOCAL_MODEL_ID` | `"Qwen/Qwen2.5-1.5B-Instruct"` | Local instruction-tuned chat LLM (`float16` on CUDA, `float32` on CPU). |
| `EMBEDDING_ID` | `"sentence-transformers/all-mpnet-base-v2"` | Local 768-dim dense embedding model (`normalize_embeddings=True`). |
| `NUM_OF_MSG_STORE` | `10` | Sliding-window cap per session (most recent 10 messages / 5 Q&A turns). |
| `CHROMA_DIR` | `./chroma_db` | Disk persistence directory to avoid re-embedding on every startup. |
| `chunk_size` / `chunk_overlap` | `700` / `100` | Fits comfortably inside `all-mpnet-base-v2`'s 384-token window while preserving context across boundaries. |
| `search_kwargs={"k": 3}` | `3` | Number of top similarity chunks retrieved per query. |
| `do_sample` | `False` | Deterministic greedy decoding for faithful, consistent answers. |
| `max_new_tokens` | `700` | Upper bound on generated tokens per assistant turn. |

---

## Key Engineering Decisions

- **Consumer-GPU VRAM Efficiency:** Running `Qwen/Qwen2.5-1.5B-Instruct` in `float16` (~3.0 GB VRAM) alongside `all-mpnet-base-v2` (~0.4 GB VRAM) fits smoothly inside a 6 GB GPU while leaving headroom for KV-cache and display rendering—without requiring external quantization binaries.
- **Sliding-Window Memory Control:** Trimming each session's history to `NUM_OF_MSG_STORE = 10` inside `get_session_history()` preserves multi-turn conversational continuity while guaranteeing bounded latency and memory footprint.
- **Strict Grounding & Auditability:** Combining deterministic greedy decoding (`do_sample=False`), strict system-prompt instructions (*say "I don't know" if absent from context*), and the GUI's **`View Sources`** chunk viewer ensures every answer is transparent and verifiable against `doc.pdf`.
- **Single-Worker Thread Safety:** Running both model import and `conversational_rag_chain.invoke()` on a single persistent background thread prevents CUDA/SQLite cross-thread contention while keeping Tkinter's main event loop 100% responsive.
