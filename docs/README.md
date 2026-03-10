# Compliance Intelligence Agents

A FastAPI service exposing three LangChain-powered agents for compliance operations:

1. **Compliance Gap Detection** – compares policy text with framework controls (NIST, ISO27001, SOC2, CIS) stored in a FAISS vector store.
2. **Evidence Validation** – evaluates whether uploaded evidence satisfies a control statement, highlighting missing concepts.
3. **Risk Identification** – scans operational intel for risk signals using rules plus LLM summarization.

---

## Architecture

```
┌───────────────────────────┐        ┌─────────────────────────┐
│  FastAPI Routers (@/api)  │  HTTP  │  Clients / Integrators  │
└──────────────┬────────────┘  ←→   └────────────┬────────────┘
               │                                  │
        include_router                           REST JSON
               │
┌──────────────▼────────────┐
│  Agents Layer (@/agents)  │
│  • ComplianceGapAgent     │
│  • EvidenceValidationAgent│
│  • RiskIdentificationAgent│
└───────┬──────────┬────────┘
        │          │
┌───────▼───┐  ┌───▼────────────────┐    ┌─────────────────────────┐
│ FAISS RAG │  │ Evidence heuristics│    │ Risk rules + LLM summary│
│ vector DB │  │ (keyword coverage) │    │ (app/services/risk_... )│
│ (app/services/vec...)             │    │                         │
└───────┬───┘  └───────────┬────────┘    └──────────────┬──────────┘
        │                  │                         config & env
        └─────► LangChain LLM factory (Gemini / Grok) ◄────────────┘
```

- **LLM factory** (`app/core/llm.py`) selects Google Gemini 2.5 Flash or Grok based on `.env`.
- **Vector store** (`app/services/vector_store.py`) loads framework controls into FAISS with sentence-transformer embeddings.
- **Risk engine** (`app/services/risk_engine.py`) provides deterministic risk detection rules.
- **Schemas** (`app/models/api.py`) define request/response contracts for the three POST endpoints.

---

## Setup

1. **Python**: install 3.11.x.
2. **Clone / download** this repository.
3. **Create env file** (already supplied as `.env` template). Ensure the following keys are set:
   ```env
   GOOGLE_API_KEY=...
   GOOGLE_MODEL=gemini-2.5-flash
   GROK_API_KEY=...
   GROK_MODEL=grok-beta
   LLM_PROVIDER=google  # or grok
   VECTOR_STORE_DIR=app/data/vector_store
   DATA_DIR=app/data
   ```
4. **Create & activate venv (Windows PowerShell)**:
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\activate
   ```
5. **Install deps**:
   ```powershell
   pip install -r requirements.txt
   ```

> Note: first start will download `sentence-transformers/all-MiniLM-L6-v2` into the user cache; ensure enough disk space (~100 MB).

---

## How to Run

### 1. Automated smoke test (no external calls)
Run the stubbed integration test that monkeypatches the LLM and vector store:
```powershell
.\.venv\Scripts\python scripts\smoke_test.py
```
Expected JSON (abbreviated):
```json
{
  "gap": { "risk_level": "LOW", "controls_detected": ["AC-1: ..."], ... },
  "evidence": { "status": "INSUFFICIENT", "gaps": ["Missing concept: ..."], ... },
  "risk": { "risks": [{"risk": "Delayed..."}, ...], "summary": "Stub reasoning" }
}
```

### 2. Start FastAPI with real LLMs
```powershell
set GOOGLE_API_KEY=...
set GROK_API_KEY=...
.\.venv\Scripts\activate
uvicorn app.main:app --reload
```
Server listens on `http://127.0.0.1:8000`. Keep this process running.

### 3. Call endpoints (PowerShell-friendly `curl.exe`)
```powershell
curl.exe -X POST "http://localhost:8000/compliance/gap-analysis" `
  -H "Content-Type: application/json" `
  -d "{\"policy\":\"Enforce MFA for admin users\",\"framework\":\"NIST\"}"

curl.exe -X POST "http://localhost:8000/evidence/validate" `
  -H "Content-Type: application/json" `
  -d "{\"control\":\"Implement MFA for admins\",\"evidence\":\"Audit log screenshot...\"}"

curl.exe -X POST "http://localhost:8000/risk/discover" `
  -H "Content-Type: application/json" `
  -d "{\"data\":[\"Patch deployment delay\",\"Multiple failed login attempts\"]}"
```
Each call returns structured JSON containing reasoning fields produced by the configured LLM.

---

## Sample Outputs (real run)

| Endpoint | Key Fields | Example |
| --- | --- | --- |
| `/compliance/gap-analysis` | `controls_detected`, `missing_controls`, `risk_level`, `reasoning` | Detects implemented controls (e.g., `AC-1`) and lists missing ones with an LLM summary of gaps.
| `/evidence/validate` | `status` (`ADEQUATE`/`PARTIAL`/`INSUFFICIENT`), `gaps`, `confidence`, `reasoning` | Flags missing keywords like `privileged`, highlights catalog control support.
| `/risk/discover` | `risks[]` (each with `risk`, `impact`, `likelihood`, `signals`), `summary` | Combines deterministic rule hits with an LLM summary paragraph.

---

## End-to-End Flow

1. **Client submits API request** (policy text, evidence description, or risk data) to FastAPI.
2. **Router dispatches to agent**:
   - Gap agent embeds policy text, queries FAISS per framework, classifies risk, then leverages Gemini/Grok for narrative reasoning.
   - Evidence agent tokenizes control vs. evidence, compares coverage, finds the closest catalog control via FAISS, and asks the LLM for a verdict.
   - Risk agent runs `risk_engine.extract_risks` for deterministic hits, then summarizes insights with the LLM.
3. **Response serialized via Pydantic** schemas to JSON.
4. **Clients consume structured output** for compliance reports, ticketing, or dashboards.

This flow enables quick compliance triage: ingest text → enrich with retrieval + reasoning → return actionable insights.

---

## Troubleshooting

- **No space left on device** while downloading embeddings: free disk space (~500 MB) and re-run `uvicorn`.
- **curl errors in PowerShell**: always use `curl.exe` (not the alias) or `Invoke-WebRequest`. Ensure the API server is running before sending requests.
- **LLM provider switch**: set `LLM_PROVIDER=grok` (and ensure `GROK_API_KEY`) to pivot to Grok models.

---

## Repository Structure

```
app/
  agents/                # Agent implementations
  api/routes.py          # FastAPI endpoints
  core/{config,llm}.py   # Settings + model factory
  models/api.py          # Pydantic schemas
  services/
    vector_store.py      # FAISS + embeddings helpers
    risk_engine.py       # Rule-based risk extraction
scripts/smoke_test.py    # Offline test harness
requirements.txt
pyproject.toml
```

You now have a complete blueprint to install, run, and extend the compliance agents system.
