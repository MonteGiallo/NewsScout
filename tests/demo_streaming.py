"""Demo dello streaming - vedi Claude generare in real-time"""

from newsscout.components.fetcher import NewsFetcher
from dotenv import load_dotenv
import sys

load_dotenv()

def demo_non_streaming():
    """Modo vecchio - aspetti tutto"""
    print("="*60)
    print("NON-STREAMING (attendi... poi tutto insieme)")
    print("="*60)
    
    fetcher = NewsFetcher(use_mock=True)
    result = fetcher.fetch_news("Latest AI breakthroughs")
    
    print(result['summary'])
    print("\n✓ Completato\n")

def demo_streaming():
    """Modo nuovo - vedi generarsi"""
    print("="*60)
    print("STREAMING (testo progressivo)")
    print("="*60)
    
    fetcher = NewsFetcher(use_mock=True)
    
    # fetch_news_stream è un generator - itera sui chunk
    for chunk in fetcher.fetch_news_stream("Latest AI breakthroughs"):
        print(chunk, end='', flush=True)  # flush=True forza output immediato
        # Opzionale: sleep per simulare typing effect
        # import time; time.sleep(0.02)
    
    print("\n\n✓ Completato\n")

if __name__ == "__main__":
    print("\n📺 Streaming Demo - NewsScout\n")
    
    # Mostra differenza
    demo_non_streaming()
    input("Premi ENTER per vedere la versione streaming...")
    demo_streaming()
    
    print("Nota la differenza? Streaming = migliore UX! 🚀")