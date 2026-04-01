# M2 Demo Mode

## Goal

Provide a meaningful zero-key onboarding path.

## Why

Without a zero-key experience, the dashboard still leaves too much setup friction before the first value moment.

## Scope

- explicit `DEMO_MODE` support
- dashboard visibility of current mode
- deterministic fallback content for first interactions
- clear path from demo mode to real mode

## Out Of Scope

- perfect realism in mocked results
- persistence-heavy demo playback system

## Dependencies

- M1 web shell in place

## Implementation Steps

- [ ] Define mode selection rules
- [ ] Implement readiness checks for required integrations
- [ ] Add zero-key fallback behavior for chat
- [ ] Add zero-key fallback behavior for analysis
- [ ] Expose mode state in the dashboard
- [ ] Document how to switch to real mode

## Validation

- local run without keys reaches a useful demo
- local run with keys reports real mode readiness correctly

## Risks

- partial mocks that still depend on live services
- confusing UX if demo mode is not clearly labelled

## Open Questions

- whether demo mode should use static fixtures, lightweight in-memory scripted responses, or a hybrid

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
