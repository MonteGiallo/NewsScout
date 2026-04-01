# Demo Dashboard Implementation Order

## Goal

Define milestone order, dependencies, validation targets, and completion criteria.

## Milestone Sequence

1. M0 Planning And Branching Foundation
2. M1 Web Shell
3. M2 Demo Mode
4. M3 Shared Service Extraction
5. M4 Observability Base
6. M5 Voice Entry
7. M6 Docs And Cleanup

## M0 Planning And Branching Foundation

Goal:

- establish plan documents and branch strategy

Definition of done:

- `plans/demo-dashboard/` exists
- base branch exists
- milestone files exist
- status and decision logs are initialized

Validation:

- repository contains the plan files
- branch naming is documented

## M1 Web Shell

Goal:

- create a single dashboard surface with at least chat and analysis sections

Dependencies:

- M0 complete

Definition of done:

- web entrypoint exists
- dashboard loads locally
- chat panel placeholder or initial flow works
- analysis panel placeholder or initial flow works
- no breakage to current CLI, Telegram, and voice entrypoints

Validation:

- targeted tests for any extracted logic
- manual local load of the dashboard

## M2 Demo Mode

Goal:

- allow a zero-key first experience

Dependencies:

- M1 complete or sufficiently advanced

Definition of done:

- explicit `demo mode` behavior exists
- dashboard explains current mode
- user can complete a meaningful first interaction without API keys

Validation:

- local run without keys reaches the dashboard
- chat and analysis produce deterministic demo outputs

## M3 Shared Service Extraction

Goal:

- separate reusable logic from interface-specific handlers

Dependencies:

- M1 and M2 may reveal the required seams

Definition of done:

- dashboard logic no longer depends directly on Telegram handler functions for core workflows
- reusable service layer exists for chat and analysis
- Telegram behavior remains intact

Validation:

- targeted tests on new services
- targeted regression tests on Telegram handlers

## M4 Observability Base

Goal:

- provide useful but lightweight visibility in the dashboard

Dependencies:

- M1 complete

Definition of done:

- observability panel exists
- basic readiness/health/activity data is shown
- instrumentation is documented

Validation:

- local manual verification
- tests where practical for readiness/aggregation logic

## M5 Voice Entry

Goal:

- expose the voice path from the dashboard in a staged, low-risk way

Dependencies:

- M1 complete
- M3 likely required

Definition of done:

- dashboard has a concrete voice entrypoint
- current voice worker path remains functional
- future richer browser voice integration is documented if not fully implemented

Validation:

- targeted voice tests where code changed
- manual validation of the chosen entry flow

## M6 Docs And Cleanup

Goal:

- make the new onboarding path discoverable and remove misleading artifacts

Dependencies:

- previous milestones complete enough to document accurately

Definition of done:

- README is demo-first
- onboarding docs are aligned
- `examples/` have an explicit fate: update, move to legacy, or remove
- deferred work is documented clearly

Validation:

- manual doc review
- quickstart walkthrough from a fresh clone mindset

## Risk Notes

- Voice is the highest-risk milestone
- Demo mode must be truly zero-key to matter
- Service extraction must avoid regressions in Telegram paths
- Documentation must not drift from implementation

## Milestone Completion Protocol

Every milestone completion or substantial milestone step should:

- update the milestone file status and checklist
- update `STATUS.md`
- update `DECISIONS.md` if non-trivial choices were made
- record deferred work explicitly
- produce a structured handoff in chat
