# RE-IQ | Smart Maintenance Triage Lens (Day 02)

A Streamlit interface for extracting structured facts from commercial real
estate maintenance tickets. AI helps organize incoming information; human
managers and deterministic rules remain responsible for dispatch in later days.
The Day 02 foundation adds a maintainable application architecture, bounded
provider retries, domain-specific errors, and rotating operational logs.

## Requirements

- Windows PowerShell
- Python 3.12
- OpenAI API key with access to a model supporting Structured Outputs

## Windows PowerShell setup

Run these commands from the repository root:

```powershell
if (-not (Test-Path .venv)) {
    py -3.12 -m venv .venv
}
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
if (-not (Test-Path .env)) {
    Copy-Item .env.example .env
}
notepad .env
```

Set `OPENAI_API_KEY` in `.env` to your own key. Do not commit or share `.env`;
it is excluded by `.gitignore`.

### Environment configuration

| Variable | Required | Default | Description |
| --- | --- | --- | --- |
| `OPENAI_API_KEY` | Yes | — | Secret API key; keep it only in `.env` or the process environment. |
| `OPENAI_MODEL` | No | `gpt-4o-mini` | OpenAI model supporting Structured Outputs. |
| `OPENAI_MAX_RETRIES` | No | `3` | Maximum total attempts for transient provider errors. |
| `OPENAI_TIMEOUT_SECONDS` | No | `30.0` | Positive request timeout in seconds. |
| `LOG_LEVEL` | No | `INFO` | Console and rotating file log level: `DEBUG`, `INFO`, `WARNING`, `ERROR`, or `CRITICAL`. |

## Run

```powershell
streamlit run frontend/dashboard.py
# Or, equivalently:
python -m streamlit run frontend/dashboard.py
```

The **Live Incoming Ticket Feed** sidebar provides four sample scenarios. Load
one, edit the request if needed, and select **Analyze Maintenance Request**.
Requests must contain 1-4000 non-whitespace characters.

The dashboard displays property, location, asset, category, issue and impact
summaries, urgency indicators, missing operational details, and the validated
JSON payload. The analyzer treats ticket text as untrusted input and validates
the model response against a strict Pydantic schema. It does not dispatch work.
Expand **System & Telemetry Status** in the sidebar to inspect the configured
model, prompt version, retry limit, and most recent operational log entries.

## Test

```powershell
python -m pytest -q
```

Tests use a mocked OpenAI client; they do not require a valid API key or make
network requests.

## Day 02 architecture

- `app/config.py` loads and validates environment settings and configures
  console plus rotating file logging in `logs/reiq.log`.
- `app/exceptions.py` defines domain errors for configuration, invalid input,
  provider failures, and model refusals.
- `app/prompts/` holds versioned prompts separately from service orchestration.
- `app/services/triage_analyzer.py` validates requests, calls OpenAI Structured
  Outputs, applies bounded exponential-backoff retries for transient errors,
  and records safe latency/token telemetry.
- `frontend/` renders the Streamlit experience; it does not dispatch work or
  implement deterministic business rules.
- `tests/` contains deterministic mocked tests. Live provider integration
  remains optional and separately marked.

The design keeps probabilistic extraction separate from deterministic business
rules. Later milestones can add a FastAPI interface (Day 03) and SQLite
persistence (Day 04); neither is part of this Day 02 implementation.

## Git branching workflow

Start each change from an up-to-date `main` branch and work on a focused
feature branch:

```powershell
git switch main
git pull --ff-only origin main
git switch -c feature/day-02-short-description
```

After implementing and testing the change, stage only the intended files,
commit, and push the branch:

```powershell
python -m pytest -q
git add README.md frontend/dashboard.py tests/
git commit -m "Describe the focused change"
git push -u origin feature/day-02-short-description
```

Open a pull request from the feature branch into `main` and merge it after
review and checks pass. To update the local main branch and remove the finished
branch after merge:

```powershell
git switch main
git pull --ff-only origin main
git branch -d feature/day-02-short-description
```

## Project layout

- `app/config.py`: immutable validated settings, `.env` loading, and idempotent
  console plus rotating-file logging setup.
- `app/exceptions.py`: domain-specific configuration, request, provider, and
  refusal errors.
- `app/schemas.py`: request validation and strict structured-output schema.
- `app/prompts/triage_prompts.py`: versioned system prompt and XML user-message
  builder.
- `app/services/triage_analyzer.py`: prompt assembly, bounded Tenacity retries,
  OpenAI extraction, and safe latency/token telemetry.
- `frontend/dashboard.py`: path-safe Streamlit triage workspace, scenario feed,
  configuration status, and recent operational logs.
- `tests/test_analyzer.py`: schema and service unit tests.
- `tests/test_dashboard.py`: scenario-feed, status, error, and result-rendering UI
  tests.
- `tests/test_config.py` and `tests/test_prompts.py`: deterministic settings,
  logging, and prompt tests.

Day 02 excludes FastAPI, SQLite, NetworkX, ChromaDB, multi-agent lease code,
SLA rules, and AIOps.
