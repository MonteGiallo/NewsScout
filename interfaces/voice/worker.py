import asyncio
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

SYSTEM_PROMPT = """
You are a helpful and concise AI News Agent.
CRITICAL RULES:
1. Speak ONLY in English.
2. Keep answers short (max 2-3 sentences).
3. NEVER read out URLs.
4. Use natural, spoken language.
5. If you find news, summarize key points immediately.
"""

# NewsAgent "cervello" - il motore di ricerca news con loop agentico
news_agent_brain = NewsAgent(api_key=ANTHROPIC_API_KEY)


@function_tool
async def search_and_analyze_news(
    ctx: RunContext,
    query: str,
    max_results: int = 5,
) -> str:
    """Search for news and provide analysis."""
    import traceback

    print(f"🔍 DEBUG TOOL: Searching for '{query}'...")

    try:
        # fetch_news is synchronous, so we run it in a thread
        result = await asyncio.to_thread(
            news_agent_brain.fetch_news,
            user_query=query,
            model="claude-3-5-haiku-latest",
        )

        # Check if the result is valid
        if not result or "summary" not in result:
            print(f"⚠️ DEBUG TOOL: Empty or invalid result: {result}")
            return "Search completed but returned no data. Please verify the backend search API."

        print("✅ DEBUG TOOL: Success")
        return result["summary"]

    except Exception as e:
        error_msg = f"An error occurred while searching for news: {str(e)}"
        print(f"❌ DEBUG TOOL ERROR: {traceback.format_exc()}")
        return error_msg


server = AgentServer()


@server.rtc_session()
async def entrypoint(ctx: JobContext):
    """Voice session entrypoint - new version with explicit lifecycle management."""
    # 1. Initialize all components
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

    # 2. Start the assistant's loop in the background.
    #    This sets up listeners and prepares the agent for interaction.
    #    The user's instruction is to call start() before connect().
    main_task = asyncio.create_task(assistant.start(agent=agent, room=ctx.room))
    await asyncio.sleep(0.5)  # Buffer for setup

    # 3. Connect to the room
    await ctx.connect()
    await asyncio.sleep(1)  # Buffer for connection to be stable

    # 4. Send the initial greeting
    #    This should now work because the session is running and connected.
    await assistant.say(
        "Hello, I'm your AI News Agent. What topic should we look into today?",
        allow_interruptions=True,
    )

    # 5. Await the main agent task to keep the session alive
    await main_task


def start_worker():
    """Public interface per avviare il voice worker da CLI"""
    cli.run_app(server)