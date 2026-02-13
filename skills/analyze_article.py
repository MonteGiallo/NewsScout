"Article Analyzer - Uses Claude to analyze individual news articles"
import anthropic
import os
import json
from typing import Dict

from agent.models import ArticleAnalysis


import logging

logger = logging.getLogger(__name__)

class ArticleAnalyzer:
    """Analyzes a single news article using Claude"""

    def __init__(self, api_key: str = None, use_mock: bool = False):
        self.client = anthropic.Anthropic(
            api_key=api_key or os.environ.get("ANTHROPIC_API_KEY")
        )
        self.use_mock = use_mock
        self.system = [
            {
                "type": "text",
                "text": (
                    "You are a news article analyst. Given an article's metadata, "
                    "provide a structured analysis. Respond ONLY with valid JSON matching this schema: "
                    '{"summary": "...", "sentiment": "positive|negative|neutral", "topics": ["..."]}'
                ),
                "cache_control": {"type": "ephemeral"}
            }
        ]

    def _build_user_message(self, article: Dict) -> str:
        return (
            f"Title: {article.get('title', 'N/A')}\n"
            f"Source: {article.get('source', 'N/A')}\n"
            f"Published: {article.get('published', 'N/A')}\n"
            f"Description: {article.get('description', 'N/A')}"
        )

    def analyze_article(self, article: Dict, model: str = "claude-haiku-4-5-20251001") -> ArticleAnalysis:
        """Analyze a single article — returns structured ArticleAnalysis."""
        if self.use_mock:
            return ArticleAnalysis(
                summary=f"Mock analysis of: {article.get('title', 'unknown')}",
                sentiment="neutral",
                topics=["mock-topic"]
            )

        messages = [{"role": "user", "content": self._build_user_message(article)}]

        try:
            response = self.client.messages.create(
                model=model,
                max_tokens=1024,
                system=self.system,
                messages=messages
            )

            text_content = next(
                (block.text for block in response.content if hasattr(block, 'text')),
                None
            )

            if text_content:
                data = json.loads(text_content)
                return ArticleAnalysis(**data)

        except (json.JSONDecodeError, KeyError, anthropic.APIError) as e:
            logger.error("Article analysis failed", exc_info=e)

        return ArticleAnalysis(
            summary="Analysis failed",
            sentiment="neutral",
            topics=[]
        )

    def analyze_article_stream(self, article: Dict, model: str = "claude-haiku-4-5-20251001"):
        """Streaming version — yields text chunks for progressive display."""
        if self.use_mock:
            yield f"**Analysis of:** {article.get('title', 'unknown')}\n\n"
            yield "**Sentiment:** neutral\n\n"
            yield "**Topics:** mock-topic\n"
            return

        messages = [{"role": "user", "content": self._build_user_message(article)}]

        # Streaming usa un system prompt diverso — chiede testo libero strutturato
        stream_system = [
            {
                "type": "text",
                "text": (
                    "You are a news article analyst. Given an article's metadata, "
                    "provide a clear analysis covering: a brief summary, the overall sentiment "
                    "(positive, negative, or neutral), and the key topics. "
                    "Format your response with markdown headers."
                ),
                "cache_control": {"type": "ephemeral"}
            }
        ]

        try:
            with self.client.messages.stream(
                model=model,
                max_tokens=1024,
                system=self.system,
                messages=messages
            ) as stream:
                for event in stream:
                    if event.type == "content_block_delta":
                        if hasattr(event.delta, 'text'):
                            yield event.delta.text
        except anthropic.APIError as e:
            logger.error("Article analysis stream failed", exc_info=e)
            yield "\n[Analysis Error]\n"

