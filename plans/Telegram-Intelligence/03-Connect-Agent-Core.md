# Step 03: Connect Telegram Bot to Agent Core (Fast Lane)

## Goal
Wire Telegram message handler to existing agent core, enable Claude Haiku function calling with Tavily tool, validate conversational query-response flow.

## Previous Context
Depends on: 01 (bot infrastructure), 02 (Tavily tool).
Uses: `/agent/core.py` (unchanged), Tavily tool from 02.

## Files
- `interfaces/telegram/handlers.py` (create): Message processing logic
- `interfaces/telegram/bot.py` (modify): Add message handler
- `agent/tools_registry.py` (create): Tool definitions for Claude
- `tests/interfaces/telegram/test_handlers.py` (create)

## Pre-Verification
```bash
git status  # Expect: on feature/telegram-bot, step 02 committed
uv run pytest  # Expect: all tests pass
```

## Implementation

### Create Tools Registry for Claude
`agent/tools_registry.py`:
```python
from tools.tavily_search import search_news

# Claude function calling schema
TAVILY_TOOL_SCHEMA = {
    "name": "search_news",
    "description": "Search for real-time news articles on a topic",
    "input_schema": {
        "type": "object",
        "properties": {
            "query": {"type": "string", "description": "Search query (e.g., 'AI regulation')"},
            "max_results": {"type": "integer", "description": "Number of results (default 5)", "default": 5}
        },
        "required": ["query"]
    }
}

TOOLS = [TAVILY_TOOL_SCHEMA]

async def execute_tool(tool_name: str, tool_input: dict):
    """Execute tool by name with input."""
    if tool_name == "search_news":
        return await search_news(**tool_input)
    raise ValueError(f"Unknown tool: {tool_name}")
```

### Create Message Handler
`interfaces/telegram/handlers.py`:
```python
import logging
from anthropic import AsyncAnthropic
from agent.tools_registry import TOOLS, execute_tool
from interfaces.telegram.config import TELEGRAM_BOT_TOKEN

logger = logging.getLogger(__name__)

# Initialize Claude client (reuse existing pattern from voice bot)
import os
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY")
client = AsyncAnthropic(api_key=ANTHROPIC_API_KEY)

async def process_message(user_query: str) -> str:
    """
    Process user message with Claude Haiku + Tavily.
    Fast Lane: conversational response <500ms target.
    """
    messages = [{"role": "user", "content": user_query}]
    
    try:
        response = await client.messages.create(
            model="claude-3-5-haiku-latest",
            max_tokens=300,
            tools=TOOLS,
            messages=messages,
        )
        
        # Handle tool use
        if response.stop_reason == "tool_use":
            tool_use = next(block for block in response.content if block.type == "tool_use")
            tool_result = await execute_tool(tool_use.name, tool_use.input)
            
            # Send tool result back to Claude
            messages.append({"role": "assistant", "content": response.content})
            messages.append({
                "role": "user",
                "content": [{
                    "type": "tool_result",
                    "tool_use_id": tool_use.id,
                    "content": str(tool_result),
                }]
            })
            
            final_response = await client.messages.create(
                model="claude-3-5-haiku-latest",
                max_tokens=300,
                tools=TOOLS,
                messages=messages,
            )
            
            return final_response.content[0].text
        
        # Direct text response
        return response.content[0].text
        
    except Exception as e:
        logger.error(f"Error processing message: {e}", exc_info=True)
        return f"Error processing query: {str(e)}"
```

### Update Bot to Use Handler
`interfaces/telegram/bot.py` (modify):
```python
# Add import
from interfaces.telegram.handlers import process_message

# Add message handler (after cmd_start)
@dp.message()
async def handle_message(message: types.Message):
    user_query = message.text
    logger.info(f"Processing query: {user_query}")
    
    # Show typing indicator
    await message.chat.do("typing")
    
    response = await process_message(user_query)
    await message.answer(response)
```

## Validation
```bash
# Start bot
uv run python -m interfaces.telegram.bot

# In Telegram
1. Send: "Latest news on Python 3.13"
2. Expect: Typing indicator → Summary with recent news (Tavily search)
3. Send: "What is quantum computing?"
4. Expect: General answer (no tool use, Claude's knowledge)

# Check logs
# Expect: "Processing query: ...", tool_use events if search triggered
```

Test via pytest:
```bash
# Mock test (add to test_handlers.py)
uv run pytest tests/interfaces/telegram/ -v
```

## Clean State
```bash
git add .
git commit -m "feat(telegram): step 03 - connect agent core with Haiku"
```

## Notes
- Fast Lane uses Haiku for <500ms response (measured in logs)
- Tool calling: Claude decides when to search vs use knowledge
- Error handling returns user-friendly message, logs full traceback
- Step 04 adds Slow Lane (Sonnet background analysis)