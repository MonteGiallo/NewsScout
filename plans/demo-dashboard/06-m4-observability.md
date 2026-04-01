# M4 Observability Base

## Goal

Expose lightweight but useful observability in the demo dashboard.

## Why

Observability strengthens the product story and gives visibility into what the system is doing during the demo.

## Scope

- health and readiness view
- recent activity feed
- basic timing or event metrics where practical
- explicit placeholder for richer future observability

## Out Of Scope

- full tracing platform
- long-term telemetry storage

## Dependencies

- M1 dashboard shell available

## Implementation Steps

- [ ] Define the minimum useful observability surface
- [ ] Instrument relevant dashboard and service events
- [ ] Add a dashboard panel for readiness, health, and recent activity
- [ ] Document deferred observability work

## Validation

- manual verification of panel content
- targeted tests for readiness or aggregation logic where practical

## Risks

- instrumentation too coupled to UI
- overbuilding before the main demo path is stable

## Open Questions

- whether in-memory event capture is sufficient for the first iteration

## Completion Protocol

Before closing a substantial step in this milestone:

- update this file status and checklist
- update `STATUS.md`
- update `DECISIONS.md` if needed
- record deferred work explicitly
- produce a structured handoff in chat

## Status

- state: pending
- owner: agent
