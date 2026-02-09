import typer
from dotenv import load_dotenv

# Load environment variables before other imports
load_dotenv()

from agent.agent import NewsAgent


def main(query: str):
    """
    AI News Agent CLI
    """
    print(f"Searching for news about: '{query}'")
    agent = NewsAgent()
    result = agent.fetch_news(query)
    
    print("\n--- Summary ---")
    print(result["summary"])
    
    print("\n--- Articles ---")
    for article in result["articles"]:
        print(f"- {article['title']} ({article['source']})")

if __name__ == "__main__":
    typer.run(main)

