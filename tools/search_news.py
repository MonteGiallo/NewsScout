# Refactored from old fetcher.py
import requests
from datetime import datetime, timedelta
from typing import List, Dict
import json
import os

import logging

logger = logging.getLogger(__name__)

def search_news_api(query:str, max_results: int = 5, days_back: int = 7) -> List[Dict]:
    """Call NewsAPI - ritorna lista di articoli o lista vuota se fallisce """
    newsapi_key = os.environ.get("NEWS_API_KEY")
    # Calcola date range
    to_date = datetime.now()
    from_date = to_date - timedelta(days=days_back)

    params = {
        "q":query,
        "apiKey": newsapi_key,
        "language": "en",
        "sortBy": "publishedAt",
        "from": from_date.strftime("%Y-%m-%d"),
        "to": to_date.strftime("%Y-%m-%d"),
        "pageSize": min(max_results,100)
    }
    
    try:
        response = requests.get(
            "https://newsapi.org/v2/everything",
            params=params,
            timeout= 10
        )

        #NewsAPI restituisce 200 anche per errori -check status in json
        data = response.json()

        if data.get("status") != "ok":
                    error_code = data.get("code", "unknown")
                    error_msg = data.get("message", "Unknown error")
                    logger.error("NewsAPI API error", extra={"code": error_code, "error_message": error_msg})
                    return[]
        #Estrai e formatta articoli
        articles = []
        for article in data.get("articles", [])[:max_results]:
             articles.append({
                  "title": article.get("title", "No title"),
                  "source": article.get("source", {}).get("name", ""),
                  "url": article.get("url",""),
                  "published": article.get("publishedAt", ""),
                  "description": (article.get("description") or "")[:200]
             })
        return articles
    
    except requests.Timeout:
        logger.error("NewsAPI request timeout after 10s")
        return []
    except requests.RequestException as e:
        logger.error("NewsAPI network error", exc_info=e)
        return []
    except json.JSONDecodeError:
        logger.error("NewsAPI invalid JSON response")
        return []

