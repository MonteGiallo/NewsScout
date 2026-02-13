import pytest
from unittest.mock import MagicMock, AsyncMock
from agent.agent import NewsAgent
import json


def _make_text_response(text: str) -> MagicMock:
    """Helper to create a mock text response from Claude."""
    text_block = MagicMock()
    text_block.text = text
    text_block.type = "text"
    response = MagicMock()
    response.stop_reason = "end_turn"
    response.content = [text_block]
    return response


def test_with_mock(mocker):
    """Test veloce con mock - no API calls"""
    print("\n" + "="*60)
    print("TEST 1: Mock mode (no API calls)")
    print("="*60)

    # Mock the Anthropic client
    mock_client_instance = MagicMock()
    mock_client_instance.messages.create.return_value = _make_text_response("This is a mock summary.")
    mocker.patch("anthropic.Anthropic", return_value=mock_client_instance)

    fetcher = NewsAgent(use_mock=True)
    result = fetcher.fetch_news("Find AI news")

    assert "summary" in result
    assert result["summary"] == "This is a mock summary."
    print(f"Summary: {result['summary'][:100]}...")
    print("✓ Mock test passed\n")


@pytest.mark.real_api
def test_with_real_api():
    """Test con NewsAPI vera - consuma 1 chiamata del free tier"""
    print("="*60)
    print("TEST 2: Real NewsAPI")
    print("="*60)

    fetcher = NewsAgent(use_mock=False)  # ← API vera
    result = fetcher.fetch_news("Recent developments in quantum computing")

    print(f"\nSummary:\n{result['summary']}\n")
    print(f"Tool calls: {result['tool_calls_made']}")
    print(f"Articles found: {result['articles_found']}")
    print("✓ Real API test passed\n")

if __name__ == "__main__":
    # Esegui entrambi
    pytest.main([__file__])