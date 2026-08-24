# Visual Claims Inspector

<div align="center">

![Python](https://img.shields.io/badge/Python-3.10%2B-blue?logo=python)
![FastAPI](https://img.shields.io/badge/FastAPI-0.115-green?logo=fastapi)
![LangGraph](https://img.shields.io/badge/LangGraph-0.5-orange)
![OpenAI](https://img.shields.io/badge/OpenAI-GPT--4o--mini-purple?logo=openai)
![License](https://img.shields.io/badge/License-MIT-yellow)

**AI-powered insurance claim photo ↔ document verification pipeline**

*Automatically compares damage photographs against claim documents using a multi-agent LangGraph pipeline and generates a structured JSON verdict.*

</div>

---

## Overview

Visual Claims Inspector is a production-style multi-agent system that answers one question:

> **Does the damage shown in the photo actually match what was claimed in the document?**

It runs four specialised AI agents in sequence — **Vision → Document → Reconciliation → Decision** — and returns a structured verdict with confidence score, mismatches, and flags.

```
Photo ──┐
        ├──► Vision Agent ──┐
        │                   ├──► Reconciliation Agent ──► Decision Agent ──► Verdict
Document Agent ─────────────┘
```

---

## Architecture

```
visual-claims-inspector/
├── app/
│   ├── agents/
│   │   ├── vision_agent.py         # Analyses damage photo → VisionOutput
│   │   ├── document_agent.py       # Parses claim document → DocumentOutput
│   │   ├── reconciliation_agent.py # Compares outputs → mismatches list
│   │   └── decision_agent.py       # Final approve / flag verdict
│   ├── schemas/
│   │   ├── state.py                # LangGraph ClaimState (Pydantic)
│   │   └── outputs.py              # Typed output schemas for all agents
│   ├── prompts/
│   │   ├── vision.yaml
│   │   ├── document.yaml
│   │   ├── reconciliation.yaml
│   │   └── decision.yaml
│   ├── config.py                   # Central config + .env loading
│   ├── graph.py                    # LangGraph StateGraph definition
│   ├── main.py                     # FastAPI application
│   ├── prompts.py                  # YAML prompt loader
│   └── utils.py                    # OpenAI client, image resize, retry decorator
├── data/samples/                   # Test images and claim documents
├── streamlit_app.py                # Interactive test UI
├── run_dev.sh                      # One-command dev launcher
├── pyproject.toml
└── .env                            # API keys (not committed)
```

### Agent Pipeline

| Agent | Input | Output | Model |
|-------|-------|--------|-------|
| **Vision Agent** | Damage photo (JPEG/PNG) | `damage_type`, `severity`, `description`, `confidence` | GPT-4o-mini Vision |
| **Document Agent** | Claim document (PDF/TXT) | `claimed_damage`, `coverage_type`, `claimed_amount`, `policy_number` | GPT-4o-mini |
| **Reconciliation Agent** | Vision + Document outputs | `mismatches[]`, `agreement_summary`, `overall_alignment` | GPT-4o-mini |
| **Decision Agent** | Reconciliation output | `status`, `confidence`, `reasoning`, `flags[]` | GPT-4o-mini |

The Vision and Document agents run **in parallel** via `asyncio.gather`, then feed sequentially into Reconciliation → Decision.

---

## Quick Start

### 1. Clone and set up environment

```bash
git clone https://github.com/NikhilDevasiaJohn/visual-claims-inspector.git
cd visual-claims-inspector

conda create -n lang python=3.12
conda activate lang
pip install -e ".[dev]"
```

### 2. Configure API key

```bash
cp .env.example .env
# Edit .env and add your OpenAI API key:
# OPENAI_API_KEY=sk-...
```

### 3. Run

```bash
# Start both API server + Streamlit UI in one command:
bash run_dev.sh
```

Then open **http://localhost:8501** in your browser.

---

## API Reference

### `POST /inspect-claim`

Accepts a multipart form with two files:

| Field | Type | Allowed MIME types |
|-------|------|--------------------|
| `image_file` | File | `image/jpeg`, `image/png`, `image/webp`, `image/gif` |
| `document_file` | File | `application/pdf`, `text/plain` |

#### Example (curl)

```bash
curl -X POST http://127.0.0.1:8000/inspect-claim \
  -F "image_file=@data/samples/damage_01_collision.png;type=image/png" \
  -F "document_file=@data/samples/claim_01_bike_collision.txt;type=text/plain"
```

#### Response

```json
{
  "request_id": "3be06f95-...",
  "status": "approved",
  "confidence": 0.92,
  "reasoning": "The image shows front fairing collision damage consistent with the filed claim.",
  "flags": [],
  "mismatches": [],
  "agreement_summary": "Photo and document are consistent — both indicate high-severity frontal collision.",
  "overall_alignment": "strong",
  "estimated_cost_usd": 0.001245,
  "tokens_used": {
    "vision":         {"input": 2971, "output": 76},
    "document":       {"input": 512,  "output": 120},
    "reconciliation": {"input": 680,  "output": 95},
    "decision":       {"input": 430,  "output": 60}
  }
}
```

### `GET /health`

```json
{"status": "ok"}
```

### Interactive Docs

Visit **http://127.0.0.1:8000/docs** for the Swagger UI.

---

## Test Datasets

Two sample datasets are included in `data/samples/`:

| Dataset | Image | Document | Expected verdict |
|---------|-------|----------|-----------------|
| **Collision match** | `damage_01_collision.png` — Honda CBR with severe front fairing damage | `claim_01_bike_collision.txt` — frontal collision claim | `approved` |
| **Flood match** | `damage_02_flood.png` — Royal Enfield submerged in floodwater | `claim_02_bike_mismatch.txt` — water/flood damage claim | `approved` |

---

## Configuration

All settings are in `app/config.py` and loaded from `.env`:

| Variable | Default | Description |
|----------|---------|-------------|
| `OPENAI_API_KEY` | — | **Required.** OpenAI API key |
| `MODEL` | `gpt-4o-mini` | OpenAI model for all agents |
| `IMAGE_MAX_EDGE_PX` | `512` | Max image dimension before resize |
| `AGENT_TIMEOUT_SECONDS` | `60` | Per-agent timeout |
| `RETRY_MAX_ATTEMPTS` | `3` | Tenacity retry attempts on rate limit |
| `MAX_FILE_SIZE_BYTES` | `10 MB` | Max upload size |

---

## Development

### Running tests

```bash
pytest tests/ -v
```

### Project structure notes

- **Prompts** are stored as YAML files in `app/prompts/` — edit them to tune agent behaviour without touching code.
- **Structured outputs** use OpenAI's `beta.chat.completions.parse` with Pydantic schemas — no JSON parsing fragility.
- **Retry logic** uses Tenacity with exponential backoff on `RateLimitError`, `APITimeoutError`, and `APIConnectionError`.
- **Document caching** hashes the document bytes and caches extracted text to `data/cache/` — avoids re-processing the same PDF twice.

---

## Cost Estimate

Typical cost per claim inspection with `gpt-4o-mini`:

| Scenario | Tokens | Cost |
|----------|--------|------|
| Simple text claim | ~4,500 total | ~$0.001 |
| Photo + long PDF | ~6,000 total | ~$0.0015 |

---

## License

MIT — see [LICENSE](LICENSE).