"""Tests for ArticleAnalyzer - mock tests written before implementation."""
from unittest.mock import patch, MagicMock
from newsscout.components.analyzer import ArticleAnalyzer
from newsscout.models import ArticleAnalysis


SAMPLE_ARTICLE = {
    "title": "AI Regulation in Europe",
    "source": "https://example.com/article",
    "published": "2025-02-05",
    "description": "The EU is considering new AI regulation frameworks."
}


class TestArticleAnalyzerMock:
    """Test analyze_article() with use_mock=True — no API calls."""

    def setup_method(self):
        self.analyzer = ArticleAnalyzer(api_key="fake-key", use_mock=True)

    def test_returns_article_analysis(self):
        result = self.analyzer.analyze_article(SAMPLE_ARTICLE)
        assert isinstance(result, ArticleAnalysis)

    def test_summary_is_nonempty(self):
        result = self.analyzer.analyze_article(SAMPLE_ARTICLE)
        assert len(result.summary) > 0

    def test_sentiment_is_valid(self):
        result = self.analyzer.analyze_article(SAMPLE_ARTICLE)
        assert result.sentiment in ("positive", "negative", "neutral")

    def test_topics_is_list(self):
        result = self.analyzer.analyze_article(SAMPLE_ARTICLE)
        assert isinstance(result.topics, list)
        assert len(result.topics) > 0


class TestArticleAnalyzerStream:
    """Test analyze_article_stream() with use_mock=True."""

    def setup_method(self):
        self.analyzer = ArticleAnalyzer(api_key="fake-key", use_mock=True)

    def test_yields_strings(self):
        chunks = list(self.analyzer.analyze_article_stream(SAMPLE_ARTICLE))
        assert len(chunks) > 0
        assert all(isinstance(c, str) for c in chunks)

    def test_combined_output_nonempty(self):
        text = "".join(self.analyzer.analyze_article_stream(SAMPLE_ARTICLE))
        assert len(text) > 0


class TestAnalyzerCacheControl:
    """Verify cache_control is set on system prompt."""

    def setup_method(self):
        self.analyzer = ArticleAnalyzer(api_key="fake-key", use_mock=True)

    def test_system_prompt_has_cache_control(self):
        assert len(self.analyzer.system) == 1
        block = self.analyzer.system[0]
        assert block["cache_control"] == {"type": "ephemeral"}


class TestAnalyzerAPICall:
    """Verify API calls receive correct kwargs."""

    def setup_method(self):
        self.analyzer = ArticleAnalyzer(api_key="fake-key", use_mock=False)

    @patch.object(ArticleAnalyzer, "client", create=True)
    def test_analyze_article_passes_system(self, mock_client):
        text_block = MagicMock()
        text_block.text = '{"summary": "test", "sentiment": "neutral", "topics": ["AI"]}'
        text_block.type = "text"

        response = MagicMock()
        response.stop_reason = "end_turn"
        response.content = [text_block]

        mock_client.messages.create.return_value = response
        self.analyzer.client = mock_client

        self.analyzer.analyze_article(SAMPLE_ARTICLE)

        call_kwargs = mock_client.messages.create.call_args.kwargs
        assert "system" in call_kwargs
        assert call_kwargs["system"] is self.analyzer.system

    @patch.object(ArticleAnalyzer, "client", create=True)
    def test_analyze_article_stream_passes_system(self, mock_client):
        mock_stream = MagicMock()
        mock_stream.__enter__ = MagicMock(return_value=mock_stream)
        mock_stream.__exit__ = MagicMock(return_value=False)
        mock_stream.__iter__ = MagicMock(return_value=iter([]))

        final_msg = MagicMock()
        final_msg.stop_reason = "end_turn"
        final_msg.content = []
        mock_stream.get_final_message.return_value = final_msg

        mock_client.messages.stream.return_value = mock_stream
        self.analyzer.client = mock_client

        list(self.analyzer.analyze_article_stream(SAMPLE_ARTICLE))

        call_kwargs = mock_client.messages.stream.call_args.kwargs
        assert "system" in call_kwargs
        assert call_kwargs["system"] is self.analyzer.system
