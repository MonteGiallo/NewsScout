# M5 Voice Entry

## Goal

Add a concrete voice entrypoint to the demo dashboard without destabilizing the existing LiveKit worker path.

## Why

Voice is a core differentiator of the project, but it should be integrated in a staged, low-risk way.

## Scope

- define the first dashboard-visible voice path
- preserve existing voice worker functionality
- document richer future browser-based voice integration if not completed in this milestone

## Out Of Scope

- complete browser-native voice UX if the infrastructure cost is too high for this phase

## Dependencies

- M1 dashboard shell complete enough
- likely M3 service extraction where needed

## Implementation Steps

- [ ] Choose the lowest-risk dashboard voice entry approach
- [ ] Wire the dashboard to the chosen voice path
- [ ] Preserve current worker startup path
- [ ] Add documentation for future richer voice integration

## Validation

- targeted tests where voice code changes
- manual run of the chosen voice entry flow

## Risks

- LiveKit browser integration complexity
- environment setup complexity compared to the rest of the dashboard

## Open Questions

- exact first-phase UX for the voice panel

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
