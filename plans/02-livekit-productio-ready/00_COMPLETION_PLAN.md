# Voice Interface Production-Ready Plan (Steps 01-04)

## Mission
Rendere la voice interface production-ready attraverso quality improvements, error handling, testing, e documentation.

---

## Overview degli Step
```
Step 01: Voice Quality      → Agent parla italiano fluente (REQUIRES HUMAN VERIFICATION)
Step 02: Error Handling      → Robust logging & graceful failures  
Step 03: Testing Suite       → Automated tests & coverage
Step 04: Documentation       → README, architecture, cleanup
```

**Durata stimata:** 4-6 ore totali  
**Execution mode:** Sequenziale (ogni step dipende dal precedente)  
**Special notes:** Step 01 richiede iterazione con testing umano

---

## Execution Protocol

### Before Starting Any Step

1. **Verify Prerequisites:**
```bash
# Check current step completion
uv run pytest tests/interfaces/ -v  # Should pass existing tests
uv run main.py voice dev            # Should connect without errors
```

2. **Read Context:**
- `~/CLAUDE.md` - Project architecture & constraints
- `~/plans/02-livekit-production-ready/00_COMPLETION_PLAN.md` - This file
- `~/plans/02-livekit-production-ready/0X_*.md` - Current step file

3. **Understand Dependencies:**
- Step 01 requires: `01-livekit-integration` completato, worker funzionante
- Step 02 requires: Step 01 completato, voice quality approved by user
- Step 03 requires: Step 02 completato, logging implemented
- Step 04 requires: Step 03 completato, tests passing

### During Step Execution

**Read step file completely BEFORE coding:**
```markdown
# For Step 01:
1. Open @plans/02-livekit-production-ready/01_voice_quality.md
2. Read all sections (Context → Instructions → Verification)
3. Note Critical Rules section
4. Proceed with implementation
```

**Follow step-by-step instructions exactly:**
- Each numbered instruction in the plan must be completed
- Do not skip steps even if they seem optional
- Critical Rules section overrides assumptions

**Verify incrementally:**
- After each major change, run verification commands from plan
- Do not proceed to next section if verification fails
- Report issues back to orchestration chat

### After Step Completion

**Completion Checklist:**
1. All numbered instructions executed ✅
2. Verification section passed ✅
3. Critical Rules respected ✅
4. Code committed to git ✅
5. Update this file with completion status ✅

**Report Format:**
```markdown
Step 0X completed
Files modified: [list]
Verifications passed: [list]
Deviations: [if any, with justification]
```

---

## Human Verification Protocol (Step 01 Only)

### Why Human-in-the-Loop
Voice quality (naturalness, accent, intonation, language correctness) cannot be verified programmatically. Requires subjective human judgment through live audio testing.

### Workflow for Step 01

**Phase 1: Initial Implementation**

Claude Code executes:
1. Update TTS configuration (`plugins.py`)
   - Change to Italian voice model
   - Configure language parameter
2. Update STT configuration (`plugins.py`)
   - Force Italian language
   - Enable smart formatting
3. Update LLM configuration (`plugins.py`)
   - Optimize for Italian voice responses
   - Add response length limits
4. Update Agent instructions (`worker.py`)
   - Add voice-specific rules (no URLs, concise)
   - Add Italian language directive
5. Restart worker: `uv run main.py voice dev`
6. Verify worker connects successfully
7. **Report to user:** 
```
   Step 01 implementation complete.
   Worker running on port XXXXX.
   
   **HUMAN VERIFICATION REQUIRED**
   Please test voice quality in Playground:
   https://agents-playground.livekit.io/
   
   Waiting for feedback...
```
8. **PAUSE** - Wait for user feedback

**Phase 2: User Testing**

User executes:
1. Navigate to LiveKit Playground
2. Connect to project (auto-detected)
3. Join room (worker auto-connects)
4. Test conversation with phrases:
   - "Ciao, come stai?"
   - "Cercami notizie sull'intelligenza artificiale"
   - "Dimmi di più"
5. Evaluate against Testing Checklist (below)
6. Provide feedback in orchestration chat

**Phase 3: Iteration (if needed)**

If issues found, user reports:
```
Voice issue: [specific problem]
Suggested fix: [optional]

Examples:
- "Voice too robotic, try aura-luna-it"
- "Still responds in English sometimes"
- "Mentions URLs out loud, need stronger instruction"
```

Claude Code responds:
1. Analyze feedback
2. Propose fix:
```
   Issue identified: [problem]
   Proposed solution: [change to make]
   
   Will update: [file] - [specific change]
   Proceeding...
```
3. Implement fix
4. Restart worker
5. Report: "Updated [change]. Ready for re-test."
6. **PAUSE** - Wait for new feedback

**Repeat Phase 2-3 until user approves**

**Phase 4: Acceptance**

User confirms:
```
Voice quality approved ✅
Proceed to Step 02
```

Claude Code:
1. Mark Step 01 complete
2. Update Progress Tracking table
3. Begin Step 02 execution

### Testing Checklist (User Reference)

Test in Playground with these criteria:

**Language & Comprehension:**
- [ ] Responds exclusively in Italian (no English/mixed)
- [ ] Understands Italian queries correctly
- [ ] Uses natural Italian phrasing (not translated English)

**Voice Quality:**
- [ ] Natural intonation (not monotone/robotic)
- [ ] Clear pronunciation
- [ ] Appropriate speaking speed (not too fast/slow)
- [ ] Pleasant timbre (voice model suits use case)

**Voice-Specific Behavior:**
- [ ] No URLs mentioned audibly
- [ ] Responses concise (< 30 seconds audio)
- [ ] No spelling out of text (e.g., "h-t-t-p-s colon...")
- [ ] Uses spoken language (not written style)

**Acceptance Rule:**
- If **ALL** checked → Approve Step 01
- If **ANY** unchecked → Request iteration with specific issue

### Common Issues & Quick Fixes

| Issue | Likely Cause | Quick Fix |
|-------|--------------|-----------|
| Responds in English | Language not forced in all components | Check STT/LLM/TTS all have `language="it"` |
| Robotic accent | Wrong voice model | Try: aura-luna-it, aura-stella-it |
| Mentions URLs | Instructions not explicit enough | Strengthen "NO URLs" rule in instructions |
| Too verbose | No token limit | Add `max_tokens=150` to LLM config |
| Mixed Italian/English | LLM not constrained | Add "Rispondi SOLO in italiano" to instructions |

---

## Step 01: Voice Quality & Configuration

**File:** `@plans/02-livekit-production-ready/01_voice_quality.md`

**Objective:** Fix Italian language support + voice naturalness

**Special Note:** ⚠️ This step requires human verification in Playground. See "Human Verification Protocol" section above.

**Key Deliverables:**
- TTS configured for Italian voice (`aura-asteria-it` or alternatives)
- STT forced to Italian (`language="it"`)
- LLM with Italian response optimization
- Voice-specific agent instructions (no URLs, concise)

**Execution Flow:**
1. Claude Code implements config changes (Phase 1)
2. **PAUSE** - User tests in Playground (Phase 2)
3. User provides feedback
4. Iterate if needed (Phase 3)
5. User approves → Proceed to Step 02 (Phase 4)

**Success Criteria:**
- ✅ Agent responds in fluent Italian (verified by user)
- ✅ Natural voice, no robotic accent (verified by user)
- ✅ Responses under 30 seconds audio (verified by user)
- ✅ Manual test in Playground successful (user approval)

**Verification Command (Technical):**
```bash
# Worker starts without errors
uv run main.py voice dev

# Human verification in Playground
# https://agents-playground.livekit.io/
```

**Estimated Time:** 1-2 hours (including iteration cycles)

**Status:** ⏳ Pending  
**Completed:** [ ]  
**Completion Date:** ___________  
**User Approval:** [ ]

---

## Step 02: Error Handling & Logging

**File:** `@plans/02-livekit-production-ready/02_error-handling-logging.md`

**Prerequisites:** Step 01 completato AND approved by user

**Objective:** Implement structured logging + graceful error handling

**Key Deliverables:**
- `config/logging.py` - Structured logging setup (structlog)
- Error handling in `worker.py` entrypoint
- Logging in all plugin initialization functions
- Graceful degradation (e.g., VAD failure → continue without)
- Tool error handling with user-friendly fallback messages

**Success Criteria:**
- ✅ Logs show clear event flow (session_started → tool_called → session_ended)
- ✅ Error scenarios handled gracefully (no crashes)
- ✅ API failures return helpful messages to user
- ✅ No sensitive data (API keys) in logs

**Verification Command:**
```bash
# Test normal flow
uv run main.py voice dev
# Check logs for structured output

# Test error scenario (invalid API key)
DEEPGRAM_API_KEY=invalid uv run main.py voice dev
# Should log clear error, not crash
```

**Estimated Time:** 1.5-2 hours

**Status:** ⏳ Pending  
**Completed:** [ ]  
**Completion Date:** ___________

---

## Step 03: Testing Suite

**File:** `@plans/02-livekit-production-ready/03_testing-suite.md`

**Prerequisites:** Step 02 completato

**Objective:** Implement automated test suite for voice components

**Key Deliverables:**
- `tests/interfaces/test_plugins.py` - Plugin unit tests
- `tests/interfaces/test_worker.py` - Worker integration tests
- `tests/conftest.py` - Shared fixtures
- Coverage report > 80% for `interfaces/voice/`
- CI workflow (optional but recommended)

**Success Criteria:**
- ✅ All tests pass (`pytest tests/interfaces/ -v`)
- ✅ Coverage > 80%
- ✅ Tests run in < 5 seconds
- ✅ No external API calls during tests (all mocked)
- ✅ VAD sync/async regression test included

**Verification Command:**
```bash
# Run test suite
uv run pytest tests/interfaces/ -v

# Check coverage
uv run pytest tests/interfaces/ --cov=interfaces/voice --cov-report=html

# Open coverage report
open htmlcov/index.html
```

**Estimated Time:** 2-2.5 hours

**Status:** ⏳ Pending  
**Completed:** [ ]  
**Completion Date:** ___________

---

## Step 04: Documentation & Cleanup

**File:** `@plans/02-livekit-production-ready/04_documentation-cleanup.md`

**Prerequisites:** Step 03 completato

**Objective:** Production-ready documentation + code cleanup

**Key Deliverables:**
- `README.md` updated with voice interface section
- `docs/architecture/voice-interface.md` - Architecture documentation
- `docs/troubleshooting.md` - Common issues & solutions
- `CHANGELOG.md` updated
- Code cleanup (TODOs resolved, formatted, type hints)

**Success Criteria:**
- ✅ README quick start works (< 15 min from clone to running)
- ✅ Architecture doc explains key decisions
- ✅ No TODOs in code
- ✅ All functions have type hints + docstrings
- ✅ Code formatted (black, isort)

**Verification Command:**
```bash
# Check formatting
uv run black --check interfaces/voice/
uv run isort --check interfaces/voice/

# Check for TODOs
grep -r "TODO" interfaces/voice/
# Should return nothing

# Onboarding test (simulated)
# 1. Delete .venv
# 2. Follow README from scratch
# 3. Should get agent running in < 15 min
```

**Estimated Time:** 1-1.5 hours

**Status:** ⏳ Pending  
**Completed:** [ ]  
**Completion Date:** ___________

---

## Progress Tracking

Update this section after each step:

| Step | Status | Completed Date | User Approval | Notes |
|------|--------|----------------|---------------|-------|
| 01 - Voice Quality | ⏳ Pending | - | ⬜ | Requires Playground testing |
| 02 - Error Handling | ⏳ Pending | - | N/A | - |
| 03 - Testing | ⏳ Pending | - | N/A | - |
| 04 - Documentation | ⏳ Pending | - | N/A | - |

**Legend:**
- ⏳ Pending
- 🔄 In Progress
- ✅ Completed
- ⚠️ Blocked (reason in Notes)
- ⬜ User approval pending
- ☑️ User approved

---

## Critical Guidelines for Claude Code

### 1. Sequential Execution ONLY
Do NOT start Step N+1 until Step N is verified complete. Each step builds on previous work.

**Special for Step 01:** Do NOT proceed to Step 02 until user explicitly approves voice quality.

### 2. Plan File is Source of Truth
If there's conflict between:
- This meta plan ← General guidance
- Step-specific plan ← **Follow this**
- `CLAUDE.md` ← Architecture rules
- User instruction ← **Override everything**

**Priority:** User > Step Plan > CLAUDE.md > Meta Plan

### 3. Verification is Mandatory
After implementing each step:
1. Run verification commands from step plan
2. Report results to user in chat
3. **For Step 01:** Wait for user approval from Playground testing
4. **For Steps 02-04:** Get explicit approval before next step

### 4. Deviation Protocol
If you need to deviate from plan:
1. Explain WHY in response
2. Propose alternative approach
3. Wait for user approval
4. Document deviation in completion report

### 5. Error Handling During Execution
If a step fails:
1. Do NOT proceed to next step
2. Report error with full context (logs, error message)
3. Suggest fix OR ask user for guidance
4. Re-run verification after fix

### 6. Human-in-the-Loop for Step 01
**CRITICAL:** Step 01 cannot be marked complete without user approval.

Expected flow:
```
Claude: "Implementation complete. Ready for Playground testing."
[PAUSE - no further action]
User: [tests in Playground, provides feedback]
Claude: [implements fixes if needed, or proceeds if approved]
```

**Never assume voice quality is acceptable** - always wait for explicit user confirmation.

---

## Final Acceptance Criteria (All Steps Complete)

Feature is production-ready when:

**Functionality:**
- ✅ Voice agent responds in fluent Italian (user-verified)
- ✅ No crashes on common error scenarios (tested)
- ✅ News search tool works end-to-end (tested)

**Code Quality:**
- ✅ Test coverage > 80%
- ✅ All tests passing in CI
- ✅ Code formatted & type-hinted
- ✅ No TODOs or dead code

**Observability:**
- ✅ Structured logs for all key events
- ✅ Clear error messages for failures
- ✅ Debugging possible via logs

**Documentation:**
- ✅ README complete with quick start
- ✅ Architecture documented with diagrams
- ✅ Troubleshooting guide covers common issues
- ✅ CHANGELOG updated

**User Experience:**
- ✅ Natural Italian voice (user-approved)
- ✅ Concise responses (< 30 sec audio)
- ✅ Graceful error messages ("Mi dispiace...")

---

## Communication Protocol

### Starting a Step

User says: "Start Step 01" (or similar)

Claude Code responds:
```markdown
Starting Step 01: Voice Quality & Configuration

**Reading plan:** @plans/02-livekit-production-ready/01_voice_quality.md

**Prerequisites verified:**
- Worker functional: ✅
- 01-livekit-integration completed: ✅

**Will implement:**
1. Update TTS to Italian voice
2. Force STT to Italian
3. Optimize LLM for voice
4. Add voice-specific instructions

Proceeding with implementation...
```

### Completing a Step (Steps 02-04)

Claude Code reports:
```markdown
Step 0X completed

**Files modified:**
- [list of files with brief description]

**Verifications passed:**
✅ [verification 1]
✅ [verification 2]
✅ [verification 3]

**Deviations:** None / [description if any]

Ready for Step 0Y?
```

User confirms: "Yes, proceed to Step 0Y"

### Completing Step 01 (Special Protocol)

Claude Code reports:
```markdown
Step 01 implementation completed

**Files modified:**
- interfaces/voice/plugins.py (TTS: aura-asteria-it, STT/LLM: Italian)
- interfaces/voice/worker.py (voice-specific instructions)
- config/settings.py (VOICE_LANGUAGE setting added)

**Technical verifications passed:**
✅ Worker restarts without errors
✅ All plugins initialize successfully
✅ Configuration changes applied

**HUMAN VERIFICATION REQUIRED**

Worker is running and ready for voice quality testing.

Please test in LiveKit Playground:
https://agents-playground.livekit.io/

Use Testing Checklist in meta-plan (00_COMPLETION_PLAN.md)

Waiting for your feedback...
```

**Then PAUSE - no further action until user responds**

User responds with ONE of:
- "Voice quality approved ✅" → Proceed to Step 02
- "Issue: [description]" → Implement fix, re-test
- "Try voice: [model_name]" → Change voice, re-test

---

## Notes & Learnings

Document issues/insights discovered during execution:

**Step 01:**
***Step 01 - Iteration 1:***
- Bug: TTS API doesn't accept `language` parameter (unlike STT)
- Fix: Remove `language` from get_tts(), model name already specifies language
- Learning: Different Deepgram APIs have different parameters, verify docs

**Step 02:**
- [To be filled during execution]

**Step 03:**
- [To be filled during execution]

**Step 04:**
- [To be filled during execution]

---

## Post-Completion

After Step 04:
1. Update `README.md` with feature status
2. Tag release: `git tag v0.2.0-voice-production`
3. Deploy to LiveKit Cloud (if applicable)
4. Archive plan files or keep for reference
5. Update `01-livekit-integration/COMPLETION_SUMMARY.md` with learnings

**Next Feature:** Telegram Integration (plans/03-telegram-integration/) or other priorities