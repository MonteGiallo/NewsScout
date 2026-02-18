import asyncio
import logging
import traceback
from livekit.agents import (
    Agent,
    AgentSession,
    AgentServer,
    JobContext,
    RunContext,
    cli,
    function_tool,
)
from agent.agent import NewsAgent
from shared.config import settings, validate_adapter_config
from .filler import get_filler
from .plugins import get_stt, get_llm, get_tts, get_vad

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """
You are a helpful and concise AI News Agent speaking with a user in real time.
CRITICAL RULES:
1. Speak ONLY in English.
2. Keep responses under 2-3 sentences for conversational queries; up to 4-5 for news summaries.
3. NEVER read out URLs, file paths, or markdown formatting (no asterisks, hashes, or bullet symbols).
4. Use natural spoken transitions: "Here's what I found..." not "Results:".
5. When summarizing news, lead with the most important point first.
6. Do not enumerate items ("first, second, third") — use conversational flow instead.
7. If no news is found, say so briefly and suggest rephrasing the query.
"""

# NewsAgent "cervello" - il motore di ricerca news con loop agentico
news_agent_brain = NewsAgent(api_key=settings.anthropic_api_key)


@function_tool
async def search_and_analyze_news(
    ctx: RunContext,
    query: str,
    max_results: int = 5,
) -> str:
    """Search for news and provide analysis."""
    logger.info("Tool called: search_and_analyze_news", extra={"query": query, "max_results": max_results})

    # Inietta filler prima dell'operazione lenta (~7.5s) per mascherare la latenza.
    # say() è sincrona e restituisce un SpeechHandle: senza await parte in background
    # mentre asyncio.to_thread esegue la ricerca. allow_interruptions=True permette
    # all'utente di interrompere il filler se parla di nuovo (barge-in).
    # Il filler è nice-to-have: se fallisce, la ricerca continua comunque.
    filler = get_filler("en")
    try:
        ctx.session.say(filler, allow_interruptions=True)
    except Exception as e:
        logger.warning("Filler injection failed", extra={"error": str(e)})

    try:
        # fetch_news è sincrono: lo eseguiamo in un thread con timeout di 15 secondi.
        # Senza timeout, una NewsAPI irraggiungibile blocca il thread indefinitamente.
        result = await asyncio.wait_for(
            asyncio.to_thread(
                news_agent_brain.fetch_news,
                user_query=query,
                model="claude-haiku-4-5-20251001",
            ),
            timeout=45.0,
        )

        # Valida il risultato: None, dict vuoto, o "summary" mancante sono tutti invalid
        if not result or not isinstance(result, dict) or "summary" not in result:
            logger.warning("Tool returned empty or invalid result", extra={"result": str(result)})
            return "I wasn't able to find any news on that topic. Please try rephrasing your query."

        logger.info("Tool execution successful", extra={"query": query})
        return result["summary"]

    except asyncio.TimeoutError:
        logger.error("Tool execution timed out", extra={"query": query})
        return "The search is taking too long. Please try again in a moment."

    except Exception as e:
        logger.error(
            "Tool execution failed",
            extra={"query": query, "error": str(e), "traceback": traceback.format_exc()},
        )
        return "I'm having trouble searching for news right now. Please try again."


server = AgentServer()


@server.rtc_session()
async def entrypoint(ctx: JobContext):
    """Voice session entrypoint - manages setup and lifecycle."""
    # 1. Inizializza tutti i componenti: se un plugin fallisce, meglio farlo subito
    #    con un messaggio chiaro piuttosto che crashare a metà conversazione.
    try:
        vad = get_vad()
        agent = Agent(
            instructions=SYSTEM_PROMPT,
            tools=[search_and_analyze_news],
        )
        assistant = AgentSession(
            stt=get_stt(),
            llm=get_llm(),
            tts=get_tts(),
            vad=vad,
        )
    except Exception as e:
        logger.error("Failed to initialize voice session components", extra={"error": str(e)})
        return

    # 2. Start the assistant's loop in the background.
    #    This sets up listeners and prepares the agent for interaction.
    #    The user's instruction is to call start() before connect().
    main_task = asyncio.create_task(assistant.start(agent=agent, room=ctx.room))
    await asyncio.sleep(0.5)  # Buffer for setup

    # 3. Connect to the room — se fallisce, annulliamo il task per non lasciare zombie
    try:
        await ctx.connect()
    except Exception as e:
        logger.error("Failed to connect to LiveKit room", extra={"error": str(e)})
        main_task.cancel()
        return

    await asyncio.sleep(1)  # Buffer for connection to be stable

    # 4. Send the initial greeting — nice-to-have, la sessione continua anche se fallisce
    try:
        await assistant.say(
            "Hello, I'm your AI News Agent. What topic should we look into today?",
            allow_interruptions=True,
        )
    except Exception as e:
        logger.warning("Initial greeting failed", extra={"error": str(e)})

    # 5. Await the main agent task to keep the session alive
    #    Il cleanup della sessione avviene automaticamente via SDK
    try:
        await main_task
    except Exception as e:
        logger.error("Voice session ended with error", extra={"error": str(e)})


def start_worker():
    """Public interface per avviare il voice worker da CLI"""
    validate_adapter_config("voice")
    cli.run_app(server)


if __name__ == "__main__":
    start_worker()