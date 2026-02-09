# Refactored from old fetcher.py
import requests
from datetime import datetime, timedelta
from typing import List, Dict
import json
import os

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
                    print(f"[NewsAPI Error] {error_code}:{error_msg}")
                    return[]
        #Estrai e formatta articoli
        articles = []
        for article in data.get("articles", [])[:max_results]:
             articles.append({
                  "title": article.get("title", "No title"),
                  "source": article.get("url",""),
                  "published": article.get("publishedAt", ""),
                  "description": article.get("description", "")[:200]
             })
        return articles
    
    except requests.Timeout:
        print("[NewsAPI Error] Request timeout after 10s")
        return []
    except requests.RequestException as e:
        print(f"[NewsAPI Error] Network error: {e}")
        return []
    except json.JSONDecodeError:
        print("[NewsAPI Error] Invalid JSON response")
        return []
