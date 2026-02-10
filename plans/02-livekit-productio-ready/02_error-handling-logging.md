# metadata
- **Task ID:** 01-livekit-integration-05
- **Date:** 2026-02-10
- **Dependencies:** Step 04 completato
- **Libraries:** `structlog` for structured logging

# Context
Worker fallisce silenziosamente su errori (VAD bug scoperto solo via Playground). Serve logging strutturato e graceful degradation.

# Goal
Implementare logging che permetta debugging + error handling robusto.

# Key Files
- `interfaces/voice/worker.py` - Add error handling
- `interfaces/voice/plugins.py` - Add logging to plugin init
- `config/logging.py` - NEW: Logging configuration
- `pyproject.toml` - Add structlog dependency

# Step-by-Step Instructions

## 1. Install Logging Library
````bash
uv add structlog
````

## 2. Create Logging Config (`config/logging.py`)
````python
import structlog
import logging
import sys

def setup_logging(level: str = "INFO"):
    """Configure structured logging for voice worker"""
    
    logging.basicConfig(
        format="%(message)s",
        stream=sys.stdout,
        level=getattr(logging, level.upper())
    )
    
    structlog.configure(
        processors=[
            structlog.contextvars.merge_contextvars,
            structlog.processors.add_log_level,
            structlog.processors.TimeStamper(fmt="iso"),
            structlog.dev.ConsoleRenderer()
        ],
        wrapper_class=structlog.make_filtering_bound_logger(
            getattr(logging, level.upper())
        ),
        context_class=dict,
        logger_factory=structlog.PrintLoggerFactory(),
        cache_logger_on_first_use=True,
    )

def get_logger(name: str):
    return structlog.get_logger(name)
````

## 3. Add Logging to Plugins (`plugins.py`)
````python
from config.logging import get_logger

logger = get_logger(__name__)

def get_stt():
    logger.info("initializing_stt", model="nova-3", language="it")
    try:
        stt = deepgram.STT(
            model="nova-3",
            language="it",
            smart_format=True,
            api_key=settings.DEEPGRAM_API_KEY
        )
        logger.info("stt_initialized")
        return stt
    except Exception as e:
        logger.error("stt_init_failed", error=str(e))
        raise

# Repeat for get_llm(), get_tts(), get_vad()
````

## 4. Add Error Handling to Worker (`worker.py`)
````python
from config.logging import get_logger, setup_logging

# At module level
setup_logging(level=os.getenv("LOG_LEVEL", "INFO"))
logger = get_logger(__name__)

@server.rtc_session()
async def entrypoint(ctx: JobContext):
    logger.info("session_started", room=ctx.room.name)
    
    try:
        await ctx.connect()
        logger.info("connected_to_room")
        
        # Plugin initialization with error handling
        try:
            vad = get_vad()
        except Exception as e:
            logger.error("vad_load_failed", error=str(e))
            # Fallback: continue without VAD (degraded mode)
            vad = None
            logger.warning("running_without_vad")
        
        session = AgentSession(
            stt=get_stt(),
            llm=get_llm(),
            tts=get_tts(),
            vad=vad,
        )
        
        agent = Agent(
            instructions="...",
            tools=[search_and_analyze_news]
        )
        
        logger.info("starting_agent_session")
        await session.start(agent=agent, room=ctx.room)
        
    except Exception as e:
        logger.error("session_failed", 
                    error=str(e), 
                    error_type=type(e).__name__,
                    room=ctx.room.name)
        raise
    finally:
        logger.info("session_ended", room=ctx.room.name)
````

## 5. Add Logging to Tool Calls

In `worker.py`, update `search_and_analyze_news`:
````python
@function_tool
async def search_and_analyze_news(
    ctx: RunContext,
    query: str,
    max_results: int = 5
) -> str:
    logger.info("tool_called", 
                tool="search_and_analyze_news",
                query=query,
                max_results=max_results)
    
    try:
        result = news_agent_brain.fetch_news(
            user_query=query,
            model="claude-haiku-4-5-20251001"
        )
        
        logger.info("news_fetched",
                   articles_found=result["articles_found"],
                   tool_calls=result["tool_calls_made"])
        
        return result["summary"]
        
    except Exception as e:
        logger.error("news_fetch_failed", 
                    query=query,
                    error=str(e))
        return "Mi dispiace, non sono riuscito a recuperare le notizie. Riprova."
````

# Verification

## Test Error Scenarios
````bash
# 1. Test with invalid API key
DEEPGRAM_API_KEY=invalid uv run main.py voice dev

# Expected: Clear error log, graceful failure message

# 2. Test with network issues (disconnect WiFi during session)
# Expected: Reconnection attempt logged, user informed

# 3. Test NewsAPI failure (mock unavailable)
# Expected: Fallback message, no crash
````

## Log Output Validation

Logs should show:
````
2026-02-10T09:30:15 [info] session_started room=playground-abc123
2026-02-10T09:30:15 [info] initializing_stt model=nova-3 language=it
2026-02-10T09:30:16 [info] stt_initialized
2026-02-10T09:30:20 [info] tool_called tool=search_and_analyze_news query="AI news"
2026-02-10T09:30:22 [info] news_fetched articles_found=5 tool_calls=1
````

# Critical Rules
- Log at INFO level for normal operations
- Log at ERROR level with full context (error type, params)
- Never log API keys/secrets
- Use structured fields (not string interpolation)
- Fail gracefully: catch exceptions, log, return user-friendly message