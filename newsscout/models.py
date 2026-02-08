from pydantic import BaseModel


class ArticleAnalysis(BaseModel):
    summary: str
    sentiment: str  # "positive" | "negative" | "neutral"
    topics: list[str]
