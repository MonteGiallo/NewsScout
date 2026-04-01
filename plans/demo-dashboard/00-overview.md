# Demo Dashboard Overview

## Goal

Build a unified demo surface for NewsScout that drastically lowers onboarding friction for new users who clone the repository.

## Why

Today the repository exposes valuable capabilities, but the first-use experience is fragmented across CLI, Telegram, and LiveKit voice. The demo should make the project understandable and usable from one entrypoint.

## Product Target

The demo dashboard should eventually provide:

- Chat powered by the existing fast lane logic
- Deep analysis powered by the existing slow lane logic
- A voice entrypoint connected to the existing LiveKit path
- An observability panel showing service status and demo activity

## Primary Success Criteria

- A user can clone the repo and reach a working demo in very few steps
- The first experience happens in a single URL or web surface
- The demo supports both `demo mode` and `real mode`
- Existing CLI, Telegram, and voice paths remain intact during development

## Non-Goals For The First Iteration

- Replacing Telegram or voice as standalone interfaces
- Building a separate frontend stack immediately
- Large architecture rewrites before a first working dashboard exists

## Constraints

- Full Python first: initial dashboard should avoid introducing a separate frontend stack
- Work must happen on isolated demo branches, not on `main`
- Existing repository behavior must not be broken during the demo effort
- All complex work should be tracked in markdown plans that are easy to update incrementally

## Current Frictions To Solve

- Multiple entrypoints with no product shell
- Environment setup is heavier than the first-use value delivered
- No zero-key experience today
- Existing `examples/` are not a reliable onboarding path and need later cleanup

## Scope Summary

In scope:

- Demo dashboard shell
- Shared service layer extraction where needed
- Demo mode zero-key experience
- Observability base layer
- Voice entrypoint planning and staged integration
- Documentation and onboarding cleanup

Out of scope for now:

- Production-grade auth
- Full frontend SPA rewrite
- Public hosted deployment workflow
- Major redesign of existing adapters beyond what the dashboard needs

## Branching Model

- Base branch: `demo/dashboard-foundation`
- Milestone branches branch off from the base branch
- Milestones merge back into the base branch
- `main` remains untouched until the demo path is stable

## Update Protocol

- Update `STATUS.md` whenever a milestone changes state
- Record non-trivial choices in `DECISIONS.md`
- Update the matching milestone file when scope or status changes
- Mark deferred work explicitly instead of silently dropping it

## Execution Protocol

Every operational chat for this initiative should begin by reading:

- `plans/demo-dashboard/00-overview.md`
- `plans/demo-dashboard/01-architecture.md`
- `plans/demo-dashboard/02-implementation-order.md`
- the relevant milestone file
- `plans/demo-dashboard/STATUS.md`
- `plans/demo-dashboard/DECISIONS.md`

Every operational chat should then:

- follow the existing plan rather than reinventing scope or architecture
- make the smallest correct change for the active milestone
- update the relevant markdown files if real implementation discoveries change the plan
- record non-essential new work as `deferred` instead of silently expanding scope
- preserve existing runtime paths unless the milestone explicitly requires deeper change

## Structured Handoff Protocol

Every operational chat should end with a structured handoff that can be pasted into the main coordination chat or the next milestone chat.

Required handoff sections:

- `Branch`
- `Milestone`
- `What was done`
- `Files changed`
- `Tests run`
- `Plan updates`
- `Decisions made`
- `Deferred / follow-ups`
- `Recommended next prompt`

The full handoff should appear in the final chat response. A short persistent version should also be reflected in `STATUS.md`.
