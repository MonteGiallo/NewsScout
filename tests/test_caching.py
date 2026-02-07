"""Tests for prompt caching configuration on system prompt and tools."""
from unittest.mock import patch, MagicMock
from newsscout.components.fetcher import NewsFetcher


def _make_end_turn_response():
    """Create a mock API response that ends the agentic loop immediately."""
    text_block = MagicMock()
    text_block.text = "Here is your news summary."
    text_block.type = "text"

    response = MagicMock()
    response.stop_reason = "end_turn"
    response.content = [text_block]
    return response


class TestCacheControl:
    """Verify cache_control is set on system prompt and tool definition."""

    def setup_method(self):
        self.fetcher = NewsFetcher(api_key="fake-key", use_mock=True)

    def test_system_prompt_has_cache_control(self):
        assert len(self.fetcher.system) == 1
        block = self.fetcher.system[0]
        assert block["cache_control"] == {"type": "ephemeral"}

    def test_tool_definition_has_cache_control(self):
        assert len(self.fetcher.tools) >= 1
        last_tool = self.fetcher.tools[-1]
        assert last_tool["cache_control"] == {"type": "ephemeral"}


class TestAPICallsReceiveSystem:
    """Verify both fetch_news and fetch_news_stream pass system to the API."""

    def setup_method(self):
        self.fetcher = NewsFetcher(api_key="fake-key", use_mock=True)

    @patch.object(NewsFetcher, "client", create=True)
    def test_fetch_news_passes_system(self, mock_client):
        mock_client.messages.create.return_value = _make_end_turn_response()
        self.fetcher.client = mock_client

        self.fetcher.fetch_news("AI news")

        call_kwargs = mock_client.messages.create.call_args.kwargs
        assert "system" in call_kwargs
        assert call_kwargs["system"] is self.fetcher.system

    @patch.object(NewsFetcher, "client", create=True)
    def test_fetch_news_stream_passes_system(self, mock_client):
        # Build a mock stream context manager (__enter__ returns self, like the SDK)
        mock_stream = MagicMock()
        mock_stream.__enter__ = MagicMock(return_value=mock_stream)
        mock_stream.__exit__ = MagicMock(return_value=False)
        mock_stream.__iter__ = MagicMock(return_value=iter([]))

        final_msg = _make_end_turn_response()
        mock_stream.get_final_message.return_value = final_msg

        mock_client.messages.stream.return_value = mock_stream
        self.fetcher.client = mock_client

        # Consume the generator to trigger the API call
        list(self.fetcher.fetch_news_stream("AI news"))

        call_kwargs = mock_client.messages.stream.call_args.kwargs
        assert "system" in call_kwargs
        assert call_kwargs["system"] is self.fetcher.system
