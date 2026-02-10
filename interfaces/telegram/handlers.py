"""Message processing per il Telegram bot.

Due lane di elaborazione:

Fast Lane (process_message):
    Haiku + agentic loop per risposte rapide (<2s).
    Claude decide autonomamente se chiamare tool.

Slow Lane (analyze_query):
    Sonnet + single shot per report strutturati (10-15s).
    Noi cerchiamo i dati con Tavily, poi li passiamo a Sonnet come contesto.
    Gira in background (asyncio.create_task) per non bloccare il bot.
"""

import os
import logging
from typing import Any

from aiogram import Bot
from anthropic import AsyncAnthropic
from dotenv import load_dotenv

from agent.prompts import ANALYSIS_SYSTEM_PROMPT
from agent.tools_registry import TOOLS, execute_tool

load_dotenv()

logger = logging.getLogger(__name__)

# Stessa logica di interfaces/telegram/config.py: leggiamo direttamente
# da os.environ per mantenere il modulo testabile (vedi commento in config.py)
_api_key: str = os.environ.get("ANTHROPIC_API_KEY", "")

# Client Anthropic async — singleton a livello di modulo.
# AsyncAnthropic è thread-safe e gestisce un pool di connessioni HTTP interno.
client: AsyncAnthropic = AsyncAnthropic(api_key=_api_key)

# Haiku: modello veloce per il Fast Lane (<500ms target)
MODEL: str = "claude-haiku-4-5-20251001"

# Sonnet: modello potente per la Slow Lane (report strutturati, 10-15s)
ANALYSIS_MODEL: str = "claude-sonnet-4-5-20250929"

# Safety net: max iterazioni dell'agentic loop.
# In pratica ne servono 2 (query → tool → risposta), ma 5 copre
# casi edge dove Claude fa più ricerche in sequenza.
MAX_ITERATIONS: int = 5

# System prompt per il Fast Lane — dice a Claude COME comportarsi:
# - Risposte brevi (è una chat, non un report)
# - Usa il tool solo per news recenti (non per domande generali)
# - Cita le fonti (URL) quando usa risultati di ricerca
SYSTEM_PROMPT: str = (
    "You are NewsScout, a concise news assistant on Telegram. "
    "Rules:\n"
    "1. Keep responses short and conversational (max 3-4 sentences).\n"
    "2. Use search_news ONLY for recent news or events after January 2025. "
    "For general knowledge questions, use your own knowledge.\n"
    "3. When citing news, include the source URL.\n"
    "4. If search returns no results, say so honestly.\n"
    "5. Respond in the same language as the user's query."
)


async def process_message(user_query: str) -> str:
    """Processa un messaggio utente attraverso l'agentic loop di Claude.

    Flusso:
    1. Manda la query a Claude Haiku con i tool disponibili
    2. Se Claude risponde con testo → restituisci (end_turn)
    3. Se Claude chiede un tool → eseguilo, manda il risultato, ripeti
    4. Dopo MAX_ITERATIONS → forza uscita con messaggio di fallback

    Args:
        user_query: Il messaggio di testo dell'utente

    Returns:
        La risposta testuale di Claude (o messaggio di errore user-friendly)
    """
    # La "messages" list è la conversation history per questa singola richiesta.
    # Ad ogni iterazione del loop aggiungiamo: risposta di Claude + risultati tool.
    messages: list[dict[str, Any]] = [{"role": "user", "content": user_query}]

    try:
        for iteration in range(MAX_ITERATIONS):
            logger.info(
                "[FastLane] Iteration %d/%d for query: %s",
                iteration + 1, MAX_ITERATIONS, user_query[:80],
            )

            response = await client.messages.create(
                model=MODEL,
                max_tokens=1024,
                system=SYSTEM_PROMPT,
                tools=TOOLS,
                messages=messages,
            )

            # --- Caso 1: Claude ha finito (risposta testuale finale) ---
            if response.stop_reason == "end_turn":
                # Cerca il primo blocco di testo nella risposta
                text = next(
                    (block.text for block in response.content if hasattr(block, "text")),
                    "No response generated.",
                )
                logger.info("[FastLane] Completed in %d iteration(s)", iteration + 1)
                return text

            # --- Caso 2: Claude vuole chiamare uno o più tool ---
            if response.stop_reason == "tool_use":
                # Aggiungi la risposta di Claude alla history
                # (contiene sia eventuali blocchi di testo che i blocchi tool_use)
                messages.append({"role": "assistant", "content": response.content})

                # Processa TUTTI i tool_use blocks (Claude può chiederne più di uno)
                tool_results: list[dict[str, Any]] = []
                for block in response.content:
                    if block.type == "tool_use":
                        logger.info(
                            "[FastLane] Tool call: %s(%s)",
                            block.name, block.input,
                        )
                        result = await execute_tool(block.name, block.input)
                        tool_results.append({
                            "type": "tool_result",
                            "tool_use_id": block.id,
                            "content": result,
                        })

                # I risultati vanno in un messaggio "user" (formato SDK Anthropic)
                messages.append({"role": "user", "content": tool_results})
                continue

            # --- Caso 3: stop_reason inatteso → esci dal loop ---
            logger.warning(
                "[FastLane] Unexpected stop_reason: %s", response.stop_reason
            )
            break

        # Se arriviamo qui, abbiamo esaurito MAX_ITERATIONS
        logger.warning("[FastLane] Max iterations reached for query: %s", user_query[:80])
        return "I took too many steps processing your request. Please try a simpler query."

    except Exception as e:
        logger.error("[FastLane] Error processing message: %s", e, exc_info=True)
        return "Sorry, something went wrong. Please try again later."


async def analyze_query(user_query: str, chat_id: int, bot: Bot) -> None:
    """Slow Lane: analisi approfondita con Sonnet.

    A differenza del Fast Lane, qui NON c'è un agentic loop.
    Il flusso è "single shot":
    1. Noi chiamiamo Tavily per ottenere notizie fresche
    2. Passiamo tutto (query + notizie) a Sonnet come contesto
    3. Sonnet genera il report strutturato in una singola risposta
    4. Mandiamo il report nella chat Telegram

    Perché single shot e non agentic loop?
    Perché vogliamo controllare noi cosa Sonnet riceve (dati già cercati),
    non fargli decidere se cercare o meno. Questo è più prevedibile
    e rende il report più consistente.

    Args:
        user_query: Il topic da analizzare (es. "AI regulation")
        chat_id: ID della chat Telegram dove mandare il report
        bot: Istanza del Bot aiogram per inviare messaggi
    """
    try:
        # Fase 1: raccogliamo dati freschi da Tavily
        # max_results=10 per dare più contesto a Sonnet (vs 5 del Fast Lane)
        logger.info("[SlowLane] Starting analysis for: %s", user_query)
        search_result = await execute_tool(
            "search_news", {"query": user_query, "max_results": 10}
        )

        # search_result è una stringa JSON (execute_tool fa json.dumps).
        # La passiamo direttamente a Sonnet come contesto testuale.
        context = f"Analyze this topic: {user_query}\n\nRecent news data:\n{search_result}"

        # Fase 2: singola chiamata a Sonnet per generare il report
        response = await client.messages.create(
            model=ANALYSIS_MODEL,
            max_tokens=2000,
            system=ANALYSIS_SYSTEM_PROMPT,
            messages=[{"role": "user", "content": context}],
        )

        report = response.content[0].text
        logger.info("[SlowLane] Analysis complete for: %s", user_query)

        # Fase 3: invio del report nella chat
        # parse_mode="Markdown" per formattare headers, bold, liste
        # Split report if too long (Telegram limit: 4096 chars)
        MAX_LENGTH = 4000  # Safety margin
        if len(report) <= MAX_LENGTH:
            await bot.send_message(chat_id, report, parse_mode="Markdown")
        else:
            # Split into chunks
            chunks = [report[i:i+MAX_LENGTH] for i in range(0, len(report), MAX_LENGTH)]
            for i, chunk in enumerate(chunks):
                header = f"📄 Part {i+1}/{len(chunks)}\n\n" if len(chunks) > 1 else ""
                await bot.send_message(chat_id, header + chunk, parse_mode="Markdown")



    except Exception as e:
        logger.error("[SlowLane] Analysis error: %s", e, exc_info=True)
        await bot.send_message(
            chat_id,
            f"Sorry, the analysis for '{user_query}' failed. Please try again later.",
        )
