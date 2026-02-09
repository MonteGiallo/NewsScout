""" NewsScout CLI - Chat interattiva con streaming"""

from newsscout.components.fetcher import NewsFetcher
from dotenv import load_dotenv
import sys

load_dotenv()

def main ():
    print("="*60)
    print("📰 NewsScout CLI - AI News Aggregator")
    print("="*60)
    print("Commands:")
    print("  - Ask for news: 'AI developments', 'quantum computing news'")
    print("  - Follow-up: 'expand on point 2', 'tell me more'")
    print("  - quit: Exit")
    print("="*60 + "\n")

    # Inizializza fetcher
    use_mock= input("Use mock data? (y/n, default=n): ").strip().lower() == "y"
    fetcher = NewsFetcher(use_mock=use_mock)

    #Conversation history - condivisa tra chiamate
    messages = []
    
    while True:
        #Input utente
        user_input = input("\n You: ").strip()

        if not user_input:
            continue

        if user_input.lower() in ['quit', 'exit', 'q']:
            print("\n Goodbye!\n")
            break

        #Aggiungi query alla history
        messages.append({"role":"user", "content": user_input})

        print("Claude: ", end='', flush=True)

        #Stream response
        assistant_response = ""
        try:
            for chunck in stream_with_history(fetcher, messages):
                print(chunck, end='', flush=True)
                assistant_response += chunck
        except KeyboardInterrupt:
            print("\n\n[Interrupted]")
            messages.pop()
            continue
        except Exception as e:
            print(f"\n\n Error: {e}")
            messages.pop()
            continue
        
        #Aggiungi risposta alla history
        messages.append({"role": "assistant", "content": assistant_response})

        print()

def stream_with_history(fetcher: NewsFetcher, messages: list):
    """
    Stream response mantenendo conversation history
    """

    model = "claude-haiku-4-5-20251001"

    for iteration in range(5):
        with fetcher.client.messages.stream(
            model=model,
            max_tokens=2048,
            tools=fetcher.tools,
            messages=messages
        ) as stream:
            #stream testo
            for event in stream:
                if event.type == "content_block_delta":
                    if hasattr(event.delta, 'text'):
                        yield event.delta.text
        final_message = stream.get_final_message()

        #Tool use?
        if final_message.stop_reason == "tool_use":
            messages.append({"role": "assistant", "content": final_message.content})

            tool_results = []
            for block in final_message.content:
                if block.type == "tool_use":
                    result = fetcher._execute_tool(block.name,block.input)
                    tool_results.append({
                        "type":"tool_result",
                        "tool_use_id": block.id,
                        "content": result
                    })
            messages.append({"role":"user", "content": tool_results})
            yield "\n\n[Searching...]\n\n"
            continue

        # Fine conversazione 
        if final_message.stop_reason == "end_turn":
            break

if __name__ == "__main__":
    main()