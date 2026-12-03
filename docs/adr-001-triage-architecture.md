# ADR-001: Maintenance Triage Architecture

- Status: Accepted
- Date: 2026-12-03

## Context

Commercial real estate maintenance teams receive a high volume of free-form
requests with inconsistent detail about the property, location, affected asset,
impact, and urgency. Manually converting these messages into actionable,
consistent intake records is a triage bottleneck. A language model can extract
and structure stated facts, but its output is probabilistic and must not own
deterministic dispatch or business decisions.

## Decision

Separate probabilistic extraction from deterministic business rules:

- Use OpenAI Structured Outputs through
  `client.beta.chat.completions.parse` with strict Pydantic schemas to produce
  validated maintenance-triage data.
- Keep prompt templates under `app/prompts/`, independent of service
  orchestration and schemas.
- Treat all external text as hostile input. Wrap incoming request text in
  `<maintenance_request>` XML tags, direct the model to treat it as data, and
  validate input and model output at application boundaries.
- Keep deterministic rules and dispatch decisions outside the LLM extraction
  step.
- Use `tenacity` for bounded retries with exponential backoff on transient
  external AI failures. Represent failures with custom domain exceptions in
  `app/exceptions.py`.
- Emit structured logs to both the console and `logs/reiq.log`, including safe
  operational metadata such as latency, outcome, and token usage. Never log
  credentials, API keys, raw secrets, or sensitive request contents.
- Verify features and fixes with deterministic mocked Pytest tests; isolate
  external-service tests behind the registered `integration` marker.

The architecture assigns configuration to `app/config.py`, contracts to
`app/schemas.py`, AI/application workflows to `app/services/`, presentation to
`frontend/`, and automated verification to `tests/`.

## Consequences

### Positive

- The extraction pipeline is auditable: prompts, schemas, service behavior,
  exceptions, and UI responsibilities have clear homes.
- Deterministic business rules remain predictable and independently testable.
- Strict schemas and mocked tests make regressions easier to detect.
- Bounded retries and file logging make transient failures more recoverable and
  operational behavior easier to diagnose without exposing secrets.
- The intake pipeline is prepared for a FastAPI boundary on Day 03 and SQLite
  persistence on Day 04.

### Trade-offs

- Additional layers and contracts require deliberate maintenance.
- Retries add bounded latency during transient provider failures.
- Unit tests must mock external integrations; live integration checks require
  separate configuration and should not be part of the default test suite.
