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


def _fetch_news(query: str):
    agent = NewsAgent()
    return agent.fetch_news(query)


@app.command()
def search(query: str):
    """Search and summarize news on a topic."""
    logger.info(f"Searching for news about: '{query}'")
    result = _fetch_news(query)

    logger.info(f"Summary: {result['summary']}")

    logger.info("--- Articles ---")
    for article in result["articles"]:
        logger.info(f"- {article['title']} ({article['source']})")


@app.command()
def demo(query: str = typer.Option("AI regulation in Europe", "--query", "-q")):
    """Run the guided primary demo command."""
    try:
        from shared.config import validate_adapter_config

        validate_adapter_config("cli")
    except ValueError as exc:
        typer.echo(f"Missing required CLI config: {exc}")
        raise typer.Exit(code=2)

    try:
        result = _fetch_news(query)
    except Exception as exc:
        logger.error("Demo news fetch failed: %s", exc)
        typer.echo("Demo unavailable right now. Please try again later.", err=True)
        raise typer.Exit(code=1)

    typer.echo("=== NewsScout Demo ===")
    typer.echo(f"Query: {query}")
    typer.echo("")
    typer.echo("Summary:")
    typer.echo(result["summary"])
    typer.echo("")
    typer.echo("Articles:")
    for index, article in enumerate(result["articles"], start=1):
        typer.echo(f"{index}. {article['title']} ({article['source']})")
    typer.echo("")
    typer.echo("Next: open DEMO.md for the guided walkthrough.")


@app.command(
    context_settings={"allow_extra_args": True, "ignore_unknown_options": True}
)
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
