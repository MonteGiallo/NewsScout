# Demo Dashboard Architecture

## Goal

Describe the target architecture for a unified demo experience while preserving the current NewsScout runtime paths.

## Architectural Direction

The dashboard should be a thin product shell built on top of the existing Python codebase, not a parallel product.

## High-Level Shape

Layers:

1. Web shell layer
2. Shared application services
3. Existing adapters and runtime integrations
4. Observability instrumentation

## Proposed Runtime Components

### 1. Web Shell

Initial implementation should be full Python first:

- server-rendered HTML or minimal HTML/JS
- one dashboard surface with sections for chat, analysis, voice, observability
- no separate frontend build pipeline in the first phase

### 2. Shared Application Services

Introduce reusable service-level entrypoints so the dashboard does not depend on Telegram handlers directly.

Expected service boundaries:

- `chat_service`: wraps fast lane style interactions
- `analysis_service`: wraps deep analysis workflow
- `readiness_service`: reports config readiness and demo/real mode state
- `observability_service`: exposes recent events, health, and basic metrics

These services should be reusable by the dashboard first and potentially by other adapters later.

### 3. Existing Runtime Integrations

Preserve current entrypoints:

- `main.py search`
- Telegram bot polling path
- LiveKit voice worker path

The dashboard should reuse core logic, not replace these paths.

### 4. Observability Layer

Start lightweight:

- health status
- config readiness
- recent tool calls or demo events
- basic response timing
- recent errors if available

Persistence can be in memory initially unless concrete needs emerge.

## Planned Dashboard Sections

### Chat

- user text input
- assistant output
- simple request/response history for the current session
- powered by a shared fast lane service

### Analyze

- topic input
- structured long-form output
- powered by a shared analysis service

### Voice

- initial placeholder or launch entrypoint
- later integration with LiveKit browser flow
- must be designed early, implemented in staged form

### Observability

- visible status of demo mode vs real mode
- health and service state
- basic activity feed

## Demo Mode And Real Mode

### Demo Mode

- should work without API keys
- must be explicit in the UI
- should provide a believable but deterministic demo path

### Real Mode

- should activate when required keys are present
- should report missing requirements clearly
- should degrade gracefully when specific integrations are unavailable

## Compatibility Rules

- Do not break current Telegram handlers while extracting reusable logic
- Do not create a second implementation of the same business flow unless temporary and documented
- Keep changes local and reversible

## Future Architecture Notes

- A separate frontend may be considered later if the dashboard outgrows the full-Python shell
- Voice browser embedding is a staged future enhancement
- Observability may later gain persistence, tracing, or richer metrics
