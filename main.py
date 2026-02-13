import sys
import typer
from dotenv import load_dotenv
import logging

# Load environment variables before other imports
load_dotenv()

from agent.agent import NewsAgent
from shared.logging_config import setup_logging

# Setup logging
setup_logging()
logger = logging.getLogger(__name__)

app = typer.Typer()


@app.command()
def search(query: str):
    """Search and summarize news on a topic."""
    logger.info(f"Searching for news about: '{query}'")
    agent = NewsAgent()
    result = agent.fetch_news(query)

    logger.info(f"Summary: {result['summary']}")

    logger.info("--- Articles ---")
    for article in result["articles"]:
        logger.info(f"- {article['title']} ({article['source']})")


@app.command(context_settings={"allow_extra_args": True, "ignore_unknown_options": True})
def voice(ctx: typer.Context):
    """Launch LiveKit voice agent."""
    from livekit.agents import cli as livekit_cli
    from interfaces.voice.worker import server as voice_server

    # Ricostruisci sys.argv con gli argomenti extra (dev, start, etc.)
    sys.argv = [sys.argv[0]] + ctx.args
    
    try:
        livekit_cli.run_app(voice_server)
    finally:
        raise typer.Exit()


if __name__ == "__main__":
    app()