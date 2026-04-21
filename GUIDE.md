# Guida Tecnica di Onboarding per NewsScout

Benvenuto a bordo, sviluppatore!

Questo non è un documento qualunque. È la mappa e la bussola per navigare nel mondo di **NewsScout**, il tuo assistente personale di notizie basato su AI. Il nostro obiettivo è ambizioso: tagliare il rumore di fondo del ciclo informativo per restituire agli utenti sintesi personalizzate e profonde, generate da un'intelligenza artificiale avanzata.

Questa guida è pensata per essere discorsiva e ad alta fedeltà tecnica. Parliamo da sviluppatore a sviluppatore. L'obiettivo è renderti autonomo e produttivo nel minor tempo possibile, mettendoti in condizione di capire non solo *cosa* fa il nostro codice, ma *perché* è stato scritto in un certo modo. Iniziamo.

## Visione del Progetto

L'obiettivo primario di NewsScout è sviluppare un sofisticato AI News Agent che sfrutta l'SDK di Anthropic. L'agente non si limita ad aggregare notizie, ma fornisce una sintesi personalizzata basata sulle preferenze e sulla cronologia di interazione dell'utente. Il sistema è progettato per essere accessibile tramite diverse interfacce: CLI, voce tramite LiveKit e chat tramite Telegram.

## Setup e Comandi Operativi

Per essere operativo, parti da qui. Questi sono i comandi essenziali per avviare, testare e gestire le dipendenze del progetto.

```bash
# 1. Clona il repository e posizionati nella root del progetto.

# 2. Installa le dipendenze esatte definite nel lock file.
# È il modo corretto per garantire che l'ambiente sia riproducibile.
uv sync

# 3. Aggiungi una nuova dipendenza (se necessario).
# Questo comando aggiornerà pyproject.toml e uv.lock.
uv add <package-name>

# 4. Esegui l'agente in modalità CLI.
# Ottimo per testare rapidamente un'interrogazione.
uv run main.py search "la tua query qui"

# 5. Esegui l'agente vocale (LiveKit) per lo sviluppo locale.
uv run main.py voice dev

# 6. Avvia il bot Telegram in modalità polling.
uv run python -m interfaces.telegram.bot

# 7. Lancia i test.
# Usiamo un marker per escludere i test che effettuano chiamate API reali (e a pagamento).
# Questa è la modalità di default e raccomandata per l'esecuzione in CI e locale.
uv run pytest -k "not real_api"
```

## Architettura e Motore

NewsScout è un sistema complesso con diversi strati. Capire come interagiscono è fondamentale.

### Tech Stack

-   **Motore AI**: Anthropic SDK (modelli Claude, es. Haiku, Sonnet)
-   **Logica Core**: Python >=3.12
-   **CLI**: Typer
-   **Gestione Pacchetti**: `uv`
-   **Configurazione**: Pydantic (`pydantic-settings`)
-   **Interfaccia Chat**: Telegram (`aiogram`)
-   **Voce & Real-time**: `livekit-agents` con plugin per Deepgram (STT/TTS) e Silero (VAD)
-   **Sorgenti Dati/Notizie**: NewsAPI, Tavily API
-   **Persistenza**: SQLite
-   **Test**: pytest, pytest-asyncio
-   **Infrastruttura**: aiohttp (Health Checks), APScheduler (Cron Jobs)

### Core Funzionale (Agentic Core)

Il cuore pulsante del progetto è il `NewsAgent` (definito in `agent/agent.py`). Questo componente implementa un **agentic loop**: un ciclo di ragionamento e azione.

1.  **Comunicazione con l'LLM**: L'agente comunica con i modelli Claude di Anthropic (il default è Haiku per velocità ed efficienza).
2.  **Tool Use**: La vera potenza emerge qui. L'agente non si limita a generare testo. Può decidere di usare una serie di *tools* (funzioni Python definite in `/tools`) per interagire con il mondo esterno, come cercare notizie tramite `NewsAPI` o fare ricerche web con `Tavily`.
3.  **Ciclo di Iterazione**: L'agente riceve una richiesta, la analizza, sceglie uno strumento, lo esegue, osserva il risultato e ripete il ciclo (fino a un massimo di 5 volte) per arricchire il suo *context*.
4.  **Sintesi Finale**: Solo quando ha raccolto informazioni a sufficienza, l'agente formula una risposta finale e la restituisce all'utente. Supporta risposte sia bufferizzate (`fetch_news`) sia in streaming (`fetch_news_stream`).

### Infrastruttura di Produzione (`shared/`)

La directory `shared/` è critica. Contiene i componenti trasversali che rendono il nostro sistema robusto e manutenibile.
-   **Configurazione (`shared/config.py`)**: Utilizziamo un oggetto `Settings` basato su Pydantic come *single source of truth*. Carica la configurazione da file `.env` e valida i dati all'avvio, prevenendo errori a runtime.
-   **Logging (`shared/logging_config.py`)**: Imposta un logger su file con rotazione. Tutto il logging dell'applicazione è standardizzato qui.
-   **Backup (`shared/backup.py`)**: Un `cron job` schedulato con APScheduler esegue un backup giornaliero del database SQLite, con una retention policy di 7 giorni.
-   **Health Checks (`shared/health_server.py`)**: Un server `aiohttp` sulla porta 8080 espone un endpoint per monitorare lo stato del database e di altri servizi critici.

### Interfacce di Comunicazione

NewsScout espone la sua logica attraverso tre canali distinti:

1.  **CLI**: L'interfaccia più diretta, utile per il debug e l'interazione rapida.
2.  **Voce (LiveKit)**: Un agente vocale real-time che adotta un pattern a "doppio agente". Un agente LiveKit gestisce la pipeline audio STT/TTS, mentre il nostro `NewsAgent` (il cervello) viene eseguito in un thread separato tramite `asyncio.to_thread()` per non bloccare l'event loop.
3.  **Telegram (aiogram)**: Un bot sofisticato con un'architettura a "doppia corsia" (*dual-lane*) per ottimizzare reattività e profondità di analisi.
    -   **Fast Lane**: Per query semplici, fornisce risposte quasi istantanee usando un modello veloce (Haiku) e l'API di Tavily.
    -   **Slow Lane**: Per comandi complessi (es. `/analyze`), avvia un'analisi più approfondita in background (`asyncio.create_task`) usando un modello più potente (Sonnet), senza bloccare l'interfaccia utente.

### Persistenza (Memory)

I dati degli utenti, i topic seguiti e la cronologia degli articoli letti sono salvati in un database **SQLite** locale (`memory/newsscout.db`). La logica di accesso e gestione è incapsulata in `memory/user_store.py`, che agisce come un Data Access Layer (DAL).

## Mappa del Codice (Domain-Driven Design)

Il codice è organizzato seguendo una struttura ispirata al Domain-Driven Design, per mantenere una chiara separazione delle responsabilità.

-   `main.py`: Entry point unificato dell'applicazione, che instrada i comandi CLI (`search`, `demo`, `voice`) usando Typer.
-   `/agent`: Il dominio core. Contiene la logica dell'agente (`NewsAgent`), i modelli Pydantic per la validazione dei dati e il registro dei `tools`.
-   `/tools`: Funzioni atomiche e riutilizzabili che l'agente può invocare. Sono wrapper di API esterne (NewsAPI, Tavily).
-   `/skills`: Workflow di alto livello che combinano logica e `tools`. Ad esempio, `ArticleAnalyzer` orchestra più chiamate per analizzare un singolo articolo.
-   `/interfaces`: Adattatori per ogni canale di comunicazione (CLI, Telegram, Voice/LiveKit). Ogni sottodirectory implementa la logica specifica per quella piattaforma.
-   `/memory`: Lo strato di persistenza. Contiene lo schema del DB (`schema.sql`) e il codice per l'interazione con SQLite.
-   `/shared`: Componenti infrastrutturali cross-cutting (config, logging, backup, health checks). Il nuovo codice deve usare questi componenti centralizzati.
-   `/tests`: Test unitari e di integrazione. Seguiamo la convenzione di separare i test `real_api` per escluderli dalle esecuzioni standard.
-   `/config`: Modulo di configurazione legacy. Non usarlo per nuovo sviluppo. La fonte di verità è `shared/config.py`.

## Sviluppo e Standard

Segui queste regole per contribuire al progetto in modo coerente.

### Strategia di Testing

I test sono una priorità. La strategia è progettata per essere robusta senza dipendere da servizi esterni durante le normali esecuzioni.
-   **Mocking**: Componenti chiave come `NewsAgent` e `ArticleAnalyzer` hanno un parametro `use_mock=True` che permette di ritornare dati predefiniti, bypassando le chiamate API.
-   **Patching**: Usiamo `unittest.mock.patch.object` per intercettare l'istanziazione dei client API e verificare i parametri delle chiamate (es. verso Anthropic).
-   **Pytest Markers**: Il marker `real_api` isola i test che costano tempo e denaro. L'esecuzione standard (`pytest`) non li include grazie al flag `-k "not real_api"`.

### Protocollo di Sviluppo

1.  **Pianifica Prima**: Per feature complesse, consulta la directory `/plans`. Segui i file markdown sequenzialmente.
2.  **Configurazione Centralizzata**: Usa sempre l'oggetto `settings` da `shared.config` per accedere alla configurazione.
3.  **Gestione Pacchetti**: Usa solo `uv sync` e `uv add`. Non usare `pip` direttamente.
4.  **Stile del Codice**: Non abbiamo un linter o formattatore automatico. La regola è: **aderisci allo stile esistente**. I nomi di variabili e le docstring sono in inglese, mentre i commenti inline sono in italiano.
5.  **Esecuzione**: Usa sempre `uv run` per lanciare script e l'applicazione, come definito in `pyproject.toml`.

### Ambiente

L'applicazione richiede **Python >=3.12**. Le chiavi API e la configurazione sono caricate da un file `.env` nella root del progetto. Fai riferimento a `.env.example` per i nomi delle variabili e a `shared/config.py` per il contratto validato.

Per il primo demo esterno, non duplicare il runbook qui. Usa `DEMO.md`, che resta il percorso canonico per outsider e maintainer.

**Surface-specific requirements**:
- **CLI, primary**: `ANTHROPIC_API_KEY` + `NEWS_API_KEY`
- **Telegram, optional**: chiavi CLI + `TELEGRAM_BOT_TOKEN` + `TAVILY_API_KEY`
- **Voice, deferred**: `ANTHROPIC_API_KEY` + `NEWS_API_KEY` + `LIVEKIT_API_KEY` + `LIVEKIT_API_SECRET` + `LIVEKIT_URL` + `DEEPGRAM_API_KEY`

Questo significa che non tutte le chiavi sono obbligatorie per ogni superficie. Per lo sviluppo e la CI locale, il comando di test documentato di default resta `uv run pytest -k "not real_api"`.

Buon lavoro!
