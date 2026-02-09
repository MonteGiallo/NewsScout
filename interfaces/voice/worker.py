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
from config.settings import ANTHROPIC_API_KEY
from .plugins import get_stt, get_llm, get_tts, get_vad

# NewsAgent "cervello" - il motore di ricerca news con loop agentico
news_agent_brain = NewsAgent(api_key=ANTHROPIC_API_KEY)


@function_tool
async def search_and_analyze_news(
    ctx: RunContext,
    query: str,
    max_results: int = 5,
) -> str:
    """Search for news and provide analysis.

    Args:
        query: News topic to search (e.g., 'AI regulation')
        max_results: Maximum articles to analyze
    """
    # fetch_news() è sincrono (usa Anthropic SDK bloccante),
    # ma LiveKit tools sono async. Funziona perché LiveKit
    # esegue i tool in un thread pool automaticamente.
    result = news_agent_brain.fetch_news(
        user_query=query,
        model="claude-haiku-4-5-20251001",
    )

    return result["summary"]


server = AgentServer()


@server.rtc_session()
async def entrypoint(ctx: JobContext):
    """Voice session entrypoint - viene chiamato per ogni nuova sessione utente"""
    await ctx.connect()

    vad = await get_vad()

    session = AgentSession(
        stt=get_stt(),
        llm=get_llm(),
        tts=get_tts(),
        vad=vad,
    )

    agent = Agent(
        instructions=(
            "You are a news assistant. When users ask about news topics, "
            "use the search_and_analyze_news tool to find and analyze articles. "
            "Keep responses concise and conversational since the user is listening, "
            "not reading. Don't read URLs aloud."
        ),
        tools=[search_and_analyze_news],
    )

    await session.start(agent=agent, room=ctx.room)


def start_worker():
    """Public interface per avviare il voice worker da CLI"""
    cli.run_app(server)
