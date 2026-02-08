"""News Fetcher - Uses Claude's tool use to search and analyze news"""
import requests
from datetime import datetime, timedelta
import anthropic
import os
from typing import List, Dict
import json

class NewsFetcher:
    """Fetches and filters news using Claude's tool use capability"""
    
    def __init__(self, api_key: str = None, newsapi_key: str = None, use_mock: bool= False):
        self.client = anthropic.Anthropic(
            api_key=api_key or os.environ.get("ANTHROPIC_API_KEY")
        )
        self.newsapi_key = newsapi_key or os.environ.get("NEWS_API_KEY")
        self.use_mock = use_mock # Flag per test - tieni il mock disponibile
        # System prompt - cached per risparmiare token nelle iterazioni dell'agentic loop
        self.system = [
            {
                "type": "text",
                "text": (
                    "You are a news research assistant. Use the search_news_api tool "
                    "to find relevant articles, then synthesize clear and informative summaries. "
                    "When multiple searches would help cover a topic, make multiple tool calls. "
                    "Always cite sources with their URLs."
                ),
                "cache_control": {"type": "ephemeral"}
            }
        ]
        # Tool schema - Claude sa come cercare news
        self.tools = [
            {
                "name": "search_news_api",
                "description": "Search for recent news articles on a specific topic from various sources",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "query": {
                            "type": "string",
                            "description": "Search query (e.g., 'AI regulation', 'climate tech startups')"
                        },
                        "max_results": {
                            "type": "integer",
                            "description": "Maximum number of articles to return (default 5)",
                            "default": 5
                        },
                        "days_back":{
                            "type": "integer",
                            "description": "Search articles from the last N days (default 7)",
                            "default": 7
                        }
                    },
                    "required": ["query"]
                },
                "cache_control": {"type": "ephemeral"}
            }
        ]
    def _search_newsapi(self, query:str, max_results: int = 5, days_back: int =7) -> List[Dict]:
        """Call NewsAPI - ritorna lista di articoli o lista vuota se fallisce """
        # Calcola date range
        to_date = datetime.now()
        from_date = to_date - timedelta(days=days_back)

        params = {
            "q":query,
            "apiKey": self.newsapi_key,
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


    def _execute_tool(self, tool_name: str, tool_input: Dict) -> str:
        """Execute a tool call - override questo in test per mock"""
        if tool_name == "search_news_api":
            # Mock per ora - sostituirai con vera API (NewsAPI, etc.)
            if self.use_mock:
                results = [
                    {
                        "title": f"[MOCK] Article about {tool_input['query']}",
                        "source": "MockSource",
                        "url": "https://example.com/mock",
                        "published": "2025-02-05",
                        "description": "This is a mock article for testing"
                    }
                ][:tool_input.get('max_results', 5)]
                return json.dumps(results)
            
            # real API mode
            results = self._search_newsapi(
                query=tool_input['query'],
                max_results=tool_input.get('max_results',5),
                days_back=tool_input.get('days_back',7)
            )

            # Se l'API fallisce , results = [] -> Claude riceve lista vuota
            # Claude è smart - capirà e dirà "no results found"
            return json.dumps(results)
        return json.dumps({"error": "Unknown tool"})
    
    def fetch_news(self, user_query: str, model: str = "claude-haiku-4-5-20251001") -> Dict:

        """
        Main entry point: user query → Claude decides how to search → returns analyzed results
        
        Returns:
            {
                "summary": "Claude's synthesis of the news",
                "articles": [{"title": ..., "source": ..., "published": ..., "description": ...}],
                "tool_calls_made": 1,
                "articles_found": 5
            }
        """
        messages = [{"role": "user", "content": user_query}]
        tool_calls_count = 0
        total_articles = 0
        all_articles = []
        
        # Loop agentico - Claude può fare multiple tool calls
        for iteration in range(5):
            response = self.client.messages.create(
                model=model,
                max_tokens=2048,
                system=self.system,
                tools=self.tools,
                messages=messages
            )
            
            # Claude ha finito (risposta testuale finale)?
            if response.stop_reason == "end_turn":
                # Estrai il testo finale
                text_content = next(
                    (block.text for block in response.content if hasattr(block, 'text')),
                    "No summary generated"
                )
                
                return {
                    "summary": text_content,
                    "articles": all_articles,
                    "tool_calls_made": tool_calls_count,
                    "articles_found": total_articles
                }

            # Claude vuole chiamare un tool?
            if response.stop_reason == "tool_use":
                # Aggiungi risposta di Claude alla history
                messages.append({"role": "assistant", "content": response.content})
                
                # Estrai tutti i tool_use blocks (Claude può chiederne più di uno)
                tool_results = []
                for block in response.content:
                    if block.type == "tool_use":
                        tool_calls_count += 1
                        result = self._execute_tool(block.name, block.input)
                        
                        # Count and collect articles
                        try:
                             articles=json.loads(result)
                             if isinstance(articles, list):
                                 total_articles += len(articles)
                                 all_articles.extend(articles)
                        except:
                             pass
                        
                        tool_results.append({
                            "type": "tool_result",
                            "tool_use_id": block.id,
                            "content": result
                        })
                
                # Aggiungi tutti i risultati in un singolo messaggio user
                messages.append({"role": "user", "content": tool_results})
                
                # Loop continua - Claude farà altra chiamata con i risultati
                continue
            
            # Safety: stop reason inaspettato
            break
        
        # Se arriviamo qui, abbiamo esaurito le iterazioni
        return {
            "summary": "Max iterations reached",
            "articles": all_articles,
            "tool_calls_made": tool_calls_count,
            "articles_found": total_articles
        }

    def fetch_news_stream(self, user_query: str, model: str = "claude-haiku-4-5-20251001"):
        """
        Streaming version - yielda chunk di testo man mano che Claude li genera
        """
        messages = [{"role": "user", "content": user_query}]

        for iteration in range(5):
            with self.client.messages.stream(
                model=model,
                max_tokens=2048,
                system=self.system,
                tools=self.tools,
                messages=messages
            ) as stream:
                # Itera sugli eventi - yielda testo in tempo reale
                for event in stream:
                    if event.type == "content_block_delta":
                        if hasattr(event.delta, 'text'):
                            yield event.delta.text

            # Stream finito - prendi il messaggio completo (ha testo + tool_use)
            final_message = stream.get_final_message()

            if final_message.stop_reason == "tool_use":
                # Usa final_message.content che include TUTTI i blocks
                messages.append({"role": "assistant", "content": final_message.content})

                tool_results = []
                for block in final_message.content:
                    if block.type == "tool_use":
                        result = self._execute_tool(block.name, block.input)
                        tool_results.append({
                            "type": "tool_result",
                            "tool_use_id": block.id,
                            "content": result
                        })

                messages.append({"role": "user", "content": tool_results})
                yield "\n\n[Searching news...]\n\n"
                continue

            if final_message.stop_reason == "end_turn":
                break
