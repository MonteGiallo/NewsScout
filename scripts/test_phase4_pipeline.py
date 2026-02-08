"""Phase 4 Pipeline Demo — fetch news then analyze individual articles (mock mode)"""

from newsscout.components.fetcher import NewsFetcher
from newsscout.components.analyzer import ArticleAnalyzer
from dotenv import load_dotenv

load_dotenv()


def main():
    # NewsFetcher mock = mock NewsAPI tool, but still calls Claude for the agentic loop
    # ArticleAnalyzer mock = fully mocked, no API calls at all
    fetcher = NewsFetcher(use_mock=True)
    analyzer = ArticleAnalyzer(use_mock=True)

    print("=" * 60)
    print("Phase 4 Pipeline Demo (mock mode — zero API calls)")
    print("=" * 60)

    # Step 1: Fetch news
    query = "AI regulation Europe"
    result = fetcher.fetch_news(query)

    print(f"\n--- Fetch Results for: '{query}' ---")
    print(f"Summary: {result['summary'][:100]}...")
    print(f"Tool calls: {result['tool_calls_made']}")
    print(f"Articles found: {result['articles_found']}")
    print(f"Raw articles: {len(result['articles'])}")

    # Step 2: Analyze top 3 articles
    articles = result["articles"][:3]

    print(f"\n--- Analyzing {len(articles)} article(s) ---\n")
    for i, article in enumerate(articles, 1):
        analysis = analyzer.analyze_article(article)
        print(f"Article {i}: {article.get('title', 'N/A')}")
        print(f"  Summary:   {analysis.summary}")
        print(f"  Sentiment: {analysis.sentiment}")
        print(f"  Topics:    {analysis.topics}")
        print()

    print("Pipeline demo complete.")


if __name__ == "__main__":
    main()
