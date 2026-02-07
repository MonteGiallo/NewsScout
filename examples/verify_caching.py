"""Verify prompt caching: 3 consecutive requests, print cache hit/miss and token savings."""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from dotenv import load_dotenv
from newsscout.components.fetcher import NewsFetcher

load_dotenv()

MODEL = "claude-haiku-4-5-20251001"
QUERIES = [
    "Latest AI regulation news",
    "Recent breakthroughs in quantum computing",
    "Climate tech startup funding",
]


def main():
    fetcher = NewsFetcher(use_mock=True)
    totals = {"input": 0, "output": 0, "cache_create": 0, "cache_read": 0}

    print("=" * 65)
    print("Prompt Caching Verification")
    print(f"Model: {MODEL} | Requests: {len(QUERIES)} | Mode: mock")
    print("=" * 65)

    for i, query in enumerate(QUERIES, 1):
        response = fetcher.client.messages.create(
            model=MODEL,
            max_tokens=1024,
            system=fetcher.system,
            tools=fetcher.tools,
            messages=[{"role": "user", "content": query}],
        )

        usage = response.usage
        cache_create = getattr(usage, "cache_creation_input_tokens", 0) or 0
        cache_read = getattr(usage, "cache_read_input_tokens", 0) or 0
        input_tokens = usage.input_tokens

        totals["input"] += input_tokens
        totals["output"] += usage.output_tokens
        totals["cache_create"] += cache_create
        totals["cache_read"] += cache_read

        status = "MISS (creating)" if cache_create > 0 else "HIT" if cache_read > 0 else "NO CACHE"

        print(f"\n--- Request {i}: \"{query}\" ---")
        print(f"  Cache:          {status}")
        print(f"  Input tokens:   {input_tokens}")
        print(f"  Cache created:  {cache_create}")
        print(f"  Cache read:     {cache_read}")
        print(f"  Output tokens:  {usage.output_tokens}")

    # Summary
    print("\n" + "=" * 65)
    print("TOTALS")
    print("=" * 65)
    print(f"  Total input tokens:    {totals['input']}")
    print(f"  Total output tokens:   {totals['output']}")
    print(f"  Cache created tokens:  {totals['cache_create']}")
    print(f"  Cache read tokens:     {totals['cache_read']}")

    if totals["cache_read"] > 0:
        # Cache reads cost 90% less than regular input tokens
        saved = totals["cache_read"] * 0.9
        print(f"\n  Tokens saved (90% on cache reads): ~{int(saved)}")
        print(f"  Cache is WORKING")
    else:
        print(f"\n  No cache hits detected.")
        print(f"  Note: cache_control requires a minimum token count to activate.")
        print(f"  With a small system prompt + 1 tool, the prefix may be below the threshold.")


if __name__ == "__main__":
    main()
