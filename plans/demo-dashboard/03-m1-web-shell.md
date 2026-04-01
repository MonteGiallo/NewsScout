# M1 Web Shell

## Goal

Create the first unified dashboard surface for NewsScout using a full-Python approach.

## Why

The project needs a visible product shell before deeper onboarding and integration work pay off.

## Scope

- introduce a web dashboard entrypoint
- render one page with sections or tabs for Chat, Analyze, Voice, Observability
- implement the minimum viable chat and analysis experience or placeholders where dependencies are not ready
- keep the implementation lightweight and close to the current Python stack

## Out Of Scope

- separate frontend framework
- full voice browser embedding
- rich observability implementation

## Dependencies

- M0 planning complete

## Implementation Steps

- [ ] Choose the backend web surface approach that best fits the current repo
- [ ] Add a dedicated dashboard entrypoint
- [ ] Build the single-page demo shell
- [ ] Add Chat section wiring or safe placeholder
- [ ] Add Analyze section wiring or safe placeholder
- [ ] Add Voice section placeholder with future path noted
- [ ] Add Observability placeholder with future path noted
- [ ] Ensure existing runtime paths remain unchanged

## Validation

- dashboard starts locally
- page renders correctly
- targeted tests for any newly extracted logic
- no regressions in existing touched code paths

## Risks

- accidental creation of interface-specific logic inside the dashboard layer
- coupling the dashboard directly to Telegram handlers

## Open Questions

- exact web framework or server approach to use in the Python-first phase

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
