# M3 Shared Service Extraction

## Goal

Extract reusable application services so the dashboard can share core logic cleanly with existing adapters.

## Why

Current Telegram-oriented flows contain logic the dashboard will need, but the dashboard should not depend on aiogram-specific handler code.

## Scope

- identify reusable seams in fast lane and analysis flows
- create shared services for dashboard use
- keep existing adapter behavior stable

## Out Of Scope

- broad architecture cleanup unrelated to dashboard needs
- large renames or repository-wide refactors

## Dependencies

- M1 and M2 should make the required seams visible

## Implementation Steps

- [ ] Identify logic in Telegram handlers that should move to services
- [ ] Add shared service modules with clear responsibilities
- [ ] Rewire the dashboard to services
- [ ] Rewire Telegram paths only where necessary
- [ ] Add focused tests for the extracted services

## Validation

- dashboard uses shared services
- Telegram behavior still works in targeted tests

## Risks

- regressions from partial extraction
- duplicate implementations if extraction is not finished cleanly

## Open Questions

- best package location for shared application services within the current repo structure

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
