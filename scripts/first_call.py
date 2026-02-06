import anthropic
import os
from dotenv import load_dotenv

load_dotenv()

# Inizializza il client - questo oggetto gestisce tutte le chiamate API
client = anthropic.Anthropic(
    api_key=os.environ.get("ANTHROPIC_API_KEY")
)
# La conversation history: un array che crescerà durante il dialogo
messages = []

def chat(user_input: str) -> str:
    # Aggiungi il messaggio dell'utente alla history
    messages.append({"role":"user", "content": user_input})

    response = client.messages.create(
        model = "claude-haiku-4-5-20251001",  # haiku per iterare veloci e a basso costo
        max_tokens=1024,
        messages=messages # Passiamo TUTTA la history
    )

    # Estrai il testo della risposta
    assistant_text = response.content[0].text

    #Aggiungi la risposta di Claude alla history - così al prossimo tuno la "ricorda"
    messages.append({"role": "assistant", "content": assistant_text})

    return assistant_text

#Loop interattivo -esci con "quit"

print("NewsScout Preview - chatta con Claude (digita 'quit' per uscire)\n")
while True:
    user_input = input("Tu: ").strip()
    if user_input.lower() == "quit":
        break
    print(f"\nClaude: {chat(user_input)}\n")
