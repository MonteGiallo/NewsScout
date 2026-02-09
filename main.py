import sys
import typer
from dotenv import load_dotenv

# Load environment variables before other imports
load_dotenv()

from agent.agent import NewsAgent

app = typer.Typer()


@app.command()
def search(query: str):
    """Search and summarize news on a topic."""
    print(f"Searching for news about: '{query}'")
    agent = NewsAgent()
    result = agent.fetch_news(query)

    print("\n--- Summary ---")
    print(result["summary"])

    print("\n--- Articles ---")
    for article in result["articles"]:
        print(f"- {article['title']} ({article['source']})")


@app.command()
def voice():
    """Launch LiveKit voice agent."""
    # Import pesanti di LiveKit solo quando serve (lazy import)
    from livekit.agents import cli as livekit_cli
    from interfaces.voice.worker import server as voice_server

    # LiveKit cli.run_app() legge sys.argv internamente per i suoi
    # sottocomandi (start, dev, console). Typer ha già consumato "voice"
    # per il routing, ma sys.argv lo contiene ancora. Lo rimuoviamo
    # così LiveKit vede solo i suoi argomenti.
    sys.argv = [sys.argv[0]] + sys.argv[2:]

    try:
        livekit_cli.run_app(voice_server)
    except SystemExit:
        #LiveKit usa sys.exit(), catchiamo e re-rais
        raise
    finally:
        #Prevent ulteriori parsing da Typer
        sys.exit(0)


if __name__ == "__main__":
    app()