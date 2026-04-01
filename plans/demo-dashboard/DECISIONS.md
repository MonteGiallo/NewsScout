# Demo Dashboard Decisions

## 2026-04-01

### Use a full-Python dashboard first

Decision:

- Build the first demo dashboard without introducing a separate frontend stack.

Why:

- Faster path to value
- Lower integration risk
- Better fit with the current repository shape

Impact:

- UI ambition is intentionally constrained in early milestones
- A separate frontend remains a future option, not a starting point

### Use a base branch plus milestone branches

Decision:

- Work from `demo/dashboard-foundation` and create milestone branches off that base branch.

Why:

- Keeps `main` safe
- Makes demo work versionable and reversible
- Supports iterative agentic development cleanly

Impact:

- Each milestone should have a dedicated branch when implementation starts
- The base branch acts as the integration branch for the demo effort

### Treat broken examples as cleanup work, not first action

Decision:

- Do not change `examples/` immediately; handle them in the final cleanup milestone.

Why:

- They are not needed to unlock the dashboard foundation
- Early cleanup would distract from building the main onboarding path

Impact:

- The cleanup milestone must explicitly decide whether to update, move to legacy, or remove them
