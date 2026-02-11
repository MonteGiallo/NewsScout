# Step 04: Slow Lane Analysis (Sonnet Background Task)

## Goal
Add `/analyze` command that triggers Claude Sonnet deep analysis as background task, sends "Analyzing..." immediately, pushes structured report when complete. Validates Fast/Slow architecture.

## Previous Context
Depends on: 03 (agent core connected).
Pattern: Fast Lane (Haiku) for conversation, Slow Lane (Sonnet) for deep work.

## Files
- `interfaces/telegram/handlers.py` (modify): Add analyze_query function
- `interfaces/telegram/bot.py` (modify): Add /analyze command
- `agent/prompts.py` (create): Sonnet analysis prompt

## Pre-Verification
```bash
git status  # Expect: step 03 committed
uv run python -m interfaces.telegram.bot  # Test bot still works
```

## Implementation

### Create Analysis Prompt
`agent/prompts.py`:
```python
ANALYSIS_SYSTEM_PROMPT = """You are a strategic analyst. Generate structured reports on topics.

Output format:
# [Topic] Analysis

## Key Points
- Point 1
- Point 2

## Deep Dive
[Detailed analysis]

## Implications
[What this means]

## Sources
[If available from tools]
"""
```

### Add Slow Lane Handler
`interfaces/telegram/handlers.py` (add function):
```python
import asyncio
from agent.prompts import ANALYSIS_SYSTEM_PROMPT

async def analyze_query(user_query: str, chat_id: int, bot):
    """
    Slow Lane: Deep analysis with Sonnet.
    Runs in background, sends result when ready.
    """
    try:
        # Use Tavily for fresh data
        search_result = await execute_tool("search_news", {"query": user_query, "max_results": 10})
        context = f"Recent news on {user_query}:\n{search_result}"
        
        response = await client.messages.create(
            model="claude-3-5-sonnet-latest",
            max_tokens=2000,
            system=ANALYSIS_SYSTEM_PROMPT,
            messages=[{"role": "user", "content": context}],
        )
        
        report = response.content[0].text
        await bot.send_message(chat_id, report, parse_mode="Markdown")
        
    except Exception as e:
        logger.error(f"Analysis error: {e}", exc_info=True)
        await bot.send_message(chat_id, f"Analysis failed: {str(e)}")
```

### Add /analyze Command
`interfaces/telegram/bot.py` (add handler):
```python
from aiogram.filters import Command

@dp.message(Command("analyze"))
async def cmd_analyze(message: types.Message):
    query = message.text.replace("/analyze", "").strip()
    if not query:
        await message.answer("Usage: /analyze [topic]\nExample: /analyze AI regulation")
        return
    
    await message.answer(f"🔍 Analyzing '{query}'... This may take 10-15 seconds.")
    
    # Launch background task
    asyncio.create_task(
        analyze_query(query, message.chat.id, message.bot)
    )

# Update /start help text
@dp.message(CommandStart())
async def cmd_start(message: types.Message):
    help_text = """NewsScout ready.

Commands:
/analyze [topic] - Deep analysis (10-15s)

Or just send a query for quick answer."""
    await message.answer(help_text)
```

## Validation
```bash
# Start bot
uv run python -m interfaces.telegram.bot

# In Telegram
1. Send: /analyze AI regulation
2. Expect immediate: "🔍 Analyzing 'AI regulation'... This may take 10-15 seconds."
3. Wait 10-15 seconds
4. Expect: Structured markdown report with Key Points, Deep Dive, Implications

# Compare with Fast Lane
5. Send: "News on AI regulation" (no /analyze)
6. Expect: Quick 2-3 sentence summary (<2 seconds)

# Check difference: Fast = Haiku conversational, Slow = Sonnet structured
```

## Clean State
```bash
git add .
git commit -m "feat(telegram): step 04 - slow lane Sonnet analysis"
```

## Notes
- Fast Lane (Haiku): <2s, conversational, for queries
- Slow Lane (Sonnet): 10-15s, structured reports, for `/analyze`
- Background task uses `asyncio.create_task` (doesn't block bot)
- Sonnet max_tokens=2000 allows detailed reports
- Step 05 adds memory to remember user preferences