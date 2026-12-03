# RE-IQ | Smart Maintenance Triage Lens (Day 01)

A Streamlit interface for extracting structured facts from commercial real
estate maintenance tickets. AI helps organize incoming information; human
managers and deterministic rules remain responsible for dispatch in later days.

## Requirements

- Windows PowerShell
- Python 3.12
- OpenAI API key with access to a model supporting Structured Outputs

## Setup

Run PowerShell from the project root:

```powershell
if (-not (Test-Path .venv)) { py -3.12 -m venv .venv }
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
```

Edit `.env` and set `OPENAI_API_KEY` to your own key. `OPENAI_MODEL` is
optional and defaults to `gpt-4o-mini`. Do not commit or share `.env`; it is
excluded by `.gitignore`.

## Run

```powershell
streamlit run frontend/dashboard.py
```

The **Live Incoming Ticket Feed** sidebar provides four sample scenarios. Load
one, edit the request if needed, and select **Analyze Maintenance Request**.
Requests must contain 1-4000 non-whitespace characters.

The dashboard displays property, location, asset, category, issue and impact
summaries, urgency indicators, missing operational details, and the validated
JSON payload. The analyzer treats ticket text as untrusted input and validates
the model response against a strict Pydantic schema. It does not dispatch work.

## Test

```powershell
python -m pytest -q
```

Tests use a mocked OpenAI client; they do not require a valid API key or make
network requests.

## Project layout

- `app/config.py`: `.env` loading, API-key validation, and logging setup.
- `app/schemas.py`: request validation and strict structured-output schema.
- `app/services/triage_analyzer.py`: prompt handling and OpenAI extraction.
- `frontend/dashboard.py`: Streamlit triage workspace and scenario feed.
- `tests/test_analyzer.py`: schema and service unit tests.
- `tests/test_dashboard.py`: scenario-feed, empty-input, and result-rendering UI tests.

Day 01 intentionally excludes FastAPI, SQLite, SLA rules, graph scoring,
multi-agent lease auditing, and AIOps.
