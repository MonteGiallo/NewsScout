# M6 Docs And Cleanup

## Goal

Align the repository onboarding story with the new demo-first product surface.

## Why

The dashboard only reduces onboarding friction if the docs and repository structure point users toward it clearly.

## Scope

- update README and quickstart flow
- align contributor-facing docs where needed
- resolve the fate of misleading or broken examples
- record deferred work clearly

## Out Of Scope

- complete rewrite of every internal doc unless required

## Dependencies

- enough implementation complete to document accurately

## Implementation Steps

- [ ] Rewrite README around the new demo-first onboarding
- [ ] Align or annotate other docs to reduce drift
- [ ] Decide the fate of `examples/`
- [ ] Execute the chosen `examples/` cleanup path
- [ ] Document future improvements explicitly

## Validation

- quickstart can be followed from docs alone
- no misleading demo instructions remain in active docs

## Risks

- documentation drift across multiple markdown files
- deleting examples too early before the dashboard path is mature

## Open Questions

- whether broken examples should be moved to `examples/legacy/` or removed entirely after replacement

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
