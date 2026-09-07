# AI Agent Evaluation Kit

A Hybrid RAG (Retrieval-Augmented Generation) evaluation kit that routes queries between structured SQL data and unstructured PDF reports, with built-in evaluation and assessment tooling.

## Overview

- **Structured data**: SQLite database (e.g. stock prices).
- **Unstructured data**: PDF reports; chunked, embedded, and searched.
- **Local LLMs**: Ollama-based; semantic caching to reduce redundant calls.
- **Evaluation**: Golden dataset, LLM-as-a-Judge metrics, and assessment tests.
  
## Prerequisites

- Python 3.11+
- Ollama installed and running locally
- Virtual environment (recommended)

## Setup

```powershell
# Create and activate virtual environment
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# Install dependencies
pip install -r requirements.txt

# Optional: copy and edit environment variables
copy .env.example .env

# Pull Ollama models
ollama pull llama3.1:8b-q4_0
ollama pull nomic-embed-text
```

### Data setup

```powershell
# Generate SQLite database
python setup_data.py

# Download PDFs
python download_pdfs.py

# Ingest PDFs into vector store
python -m src.ingest
```

## Run

```powershell
# Start API server
uvicorn src.api:app --host 127.0.0.1 --port 8000 --reload
```

Server: `http://127.0.0.1:8000`

### Tests and evaluation

```powershell
# Assessment checks (server must be running)
.\tests\run_assessment_checks.ps1

# Pytest suite
python -m pytest tests/test_assessment.py -v

# Run evaluation
python eval/run_eval.py
```

### CI

```powershell
# Windows
run_ci.bat

# Linux / Mac
bash run_ci.sh
```

## Project structure

- `src/` — API, agent graph, retriever, SQL tools, config, ingest.
- `tests/` — Assessment tests and scripts.
- `eval/` — Evaluation harness and golden dataset.
- `setup_data.py`, `download_pdfs.py` — Data setup.
- `golden_dataset.json` — Evaluation questions and expected behavior.

## License

Eng Manar Ali
