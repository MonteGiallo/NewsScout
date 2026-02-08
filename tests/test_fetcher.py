from newsscout.components.fetcher import NewsFetcher
from dotenv import load_dotenv

load_dotenv()

def test_with_mock():
    """Test veloce con mock - $0"""
    print("\n" + "="*60)
    print("TEST 1: Mock mode (no API calls)")
    print("="*60)
    
    fetcher = NewsFetcher(use_mock=True)
    result = fetcher.fetch_news("Find AI news")
    
    assert "articles" in result
    assert isinstance(result["articles"], list)
    print(f"Summary: {result['summary'][:100]}...")
    print(f"Tool calls: {result['tool_calls_made']}")
    print(f"Articles: {len(result['articles'])}")
    print("✓ Mock test passed\n")

def test_with_real_api():
    """Test con NewsAPI vera - consuma 1 chiamata del free tier"""
    print("="*60)
    print("TEST 2: Real NewsAPI")
    print("="*60)
    
    fetcher = NewsFetcher(use_mock=False)  # ← API vera
    result = fetcher.fetch_news("Recent developments in quantum computing")
    
    print(f"\nSummary:\n{result['summary']}\n")
    print(f"Tool calls: {result['tool_calls_made']}")
    print(f"Articles found: {result['articles_found']}")
    print("✓ Real API test passed\n")

if __name__ == "__main__":
    # Esegui entrambi
    test_with_mock()
    test_with_real_api()
    
    print("All tests passed! 🚀")