# Step 07: End-to-End Testing

## Goal
Create comprehensive test suite covering full user journeys (query → analysis → follow → notification), document usage in GUIDE.md, validate production readiness.

## Previous Context
Depends on: All previous steps (01-06).

## Files
- `tests/e2e/test_telegram_flow.py` (create): Integration tests
- `GUIDE.md` (modify): Add Telegram usage section
- `.env.example` (create): Template for setup

## Pre-Verification
```bash
git status  # Expect: step 06 committed
uv run python -m interfaces.telegram.bot  # Bot runs without errors
```

## Implementation

### Create E2E Tests
`tests/e2e/test_telegram_flow.py`:
```python
import pytest
import asyncio
from memory.user_store import init_db, add_user, follow_topic, get_followed_topics
from interfaces.telegram.handlers import process_message, analyze_query
from tools.tavily_search import search_news

@pytest.mark.asyncio
async def test_full_user_journey():
    """Test: User setup → query → follow → memory persists."""
    # Setup
    await init_db()
    test_user_id = 999999
    await add_user(test_user_id)
    
    # Follow topic
    success = await follow_topic(test_user_id, "AI testing")
    assert success
    
    # Verify persistence
    topics = await get_followed_topics(test_user_id)
    assert "AI testing" in topics
    
    # Query (Fast Lane)
    response = await process_message("Latest news on AI")
    assert len(response) > 0
    assert "error" not in response.lower()

@pytest.mark.asyncio
async def test_tavily_integration():
    """Test: Tavily returns recent news."""
    result = await search_news("Python", max_results=3)
    assert "results" in result
    assert len(result["results"]) > 0
    # Check freshness (published date should be recent)
    # Note: actual validation depends on Tavily response format

@pytest.mark.asyncio
async def test_memory_deduplication():
    """Test: Followed topic deduplication works."""
    await init_db()
    test_user_id = 999998
    
    # Follow same topic twice
    first = await follow_topic(test_user_id, "dedup test")
    second = await follow_topic(test_user_id, "dedup test")
    
    assert first is True
    assert second is False  # Already following
    
    topics = await get_followed_topics(test_user_id)
    assert topics.count("dedup test") == 1
```

Run tests:
```bash
uv run pytest tests/e2e/ -v
```

### Document Usage
Update `GUIDE.md`:
```markdown
# NewsScout User Guide

## Telegram Bot

### Setup
1. Install dependencies: `uv sync`
2. Copy `.env.example` to `.env`
3. Add Telegram bot token (from @BotFather)
4. Add Tavily API key (from tavily.com)
5. Run: `uv run python -m interfaces.telegram.bot`

### Commands
- `/start` - Show help
- `/follow [topic]` - Track topic (e.g., `/follow Python`)
- `/unfollow [topic]` - Stop tracking
- `/list` - Show followed topics
- `/analyze [topic]` - Deep analysis report (10-15s)
- Or send any query for quick answer

### Features
- **Fast Answers**: Send query, get instant summary (Claude Haiku + Tavily)
- **Deep Analysis**: Use `/analyze` for structured reports (Claude Sonnet)
- **Proactive Notifications**: Follow topics, get notified of new articles (checks every 30 min)
- **Memory**: Bot remembers followed topics across restarts

### Voice Bot
[Existing voice bot documentation...]
```

### Create .env.example
`.env.example`:
```env
# Anthropic API
ANTHROPIC_API_KEY=sk-ant-...

# Telegram
TELEGRAM_BOT_TOKEN=123456789:ABCdef...

# Tavily
TAVILY_API_KEY=tvly-...

# Notifications (optional)
NOTIFICATION_CHECK_INTERVAL=1800  # 30 minutes
```

## Validation

### Manual E2E Test
```bash
# Fresh start
rm memory/newsscout.db  # Clear DB
uv run python -m interfaces.telegram.bot

# Full user journey
1. /start → Welcome message
2. "News on AI regulation" → Quick summary
3. /analyze AI regulation → Structured report
4. /follow Python → Confirmation
5. /list → Shows "Python"
6. Wait for notification (or trigger manually by checking logs)
7. Stop bot, restart → /list still shows "Python"
```

### Automated Tests
```bash
uv run pytest tests/e2e/ -v
# Expect: All tests pass
```

### Performance Check
```bash
# Measure Fast Lane latency
time echo "News on Python" | ... # Should be <2s
```

## Clean State
```bash
git add .
git commit -m "feat(telegram): step 07 - e2e testing and docs"
git tag telegram-v1.0
```

## Notes
- E2E tests use real Tavily API (may consume quota)
- For CI/CD: mock Tavily in tests or use test API key
- GUIDE.md now documents both Telegram and Voice interfaces
- Production checklist:
  - [ ] Set `NOTIFICATION_CHECK_INTERVAL=1800` (30 min)
  - [ ] Monitor Tavily quota usage
  - [ ] Set up error alerting (e.g., Sentry)
  - [ ] Consider webhook deployment (Railway/Fly.io)

## Next Steps (Beyond This Feature)
- Port Tavily + Fast/Slow to voice bot (Opzione A)
- Add `/stats` command (Tavily usage, followed topics count)
- Multi-user notification batching (scale for 100+ users)
- Webhook deployment guide