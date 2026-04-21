# DEMO

## Support Matrix

| Surface | Status | Minimum env keys | What it means for an outsider demo |
|---|---|---|---|
| CLI | Primary | `ANTHROPIC_API_KEY`, `NEWS_API_KEY` | This is the canonical demo path. Use this for the first run. |
| Telegram | Optional | `ANTHROPIC_API_KEY`, `NEWS_API_KEY`, `TELEGRAM_BOT_TOKEN`, `TAVILY_API_KEY` | Available only if you want to show the bot after the CLI demo works. |
| Voice | Deferred | `ANTHROPIC_API_KEY`, `NEWS_API_KEY`, `LIVEKIT_API_KEY`, `LIVEKIT_API_SECRET`, `LIVEKIT_URL`, `DEEPGRAM_API_KEY` | Not part of the demo-ready path. Do not treat it as required for a first demo. |

CLI = Primary  
Telegram = Optional  
Voice = Deferred

## Primary Path (CLI)

Use this path for the first external demo. It is the shortest route from clone to visible value.

1. Install dependencies.

   ```bash
   uv sync
   ```

2. Create a local environment file.

   ```bash
   cp .env.example .env
   ```

3. Edit `.env` and fill only these keys for the CLI demo:

   - `ANTHROPIC_API_KEY`
   - `NEWS_API_KEY`

   Leave Telegram and voice keys alone for this primary run.

4. Run the canonical demo command.

   ```bash
   uv run main.py demo --query "AI regulation in Europe"
   ```

Expected result:

- The command prints `=== NewsScout Demo ===`.
- You see the query, a short summary, and a numbered article list.
- The run ends cleanly with `Next: open DEMO.md for the guided walkthrough.`

### 3 to 5 minute demo story

Start by saying NewsScout is an AI news assistant with multiple surfaces, but this demo uses the CLI because it has the lowest setup cost. Run the command live and frame the query as a realistic topic an analyst or product person might ask about. As the output appears, point to three things: the generated summary, the article list with sources, and the fact that the same project also has optional Telegram and later voice surfaces.

Success looks like a calm, linear flow. Clone the repo, add two keys, run one command, get a useful answer with named sources. If the audience leaves with that mental model, the demo worked.

## Optional Telegram

Telegram is not part of the primary path. Show it only after the CLI demo succeeds, and keep it bounded to one representative journey.

Use Telegram only if `.env` already contains exactly these optional-surface keys:

- `ANTHROPIC_API_KEY`
- `NEWS_API_KEY`
- `TAVILY_API_KEY`
- `TELEGRAM_BOT_TOKEN`

Startup command:

```bash
uv run python -m interfaces.telegram.bot
```

Expected startup signal:

- `Starting NewsScout Telegram bot polling...`

Optional health check after startup:

```bash
curl http://localhost:8080/health
```

A healthy response should return HTTP 200 with JSON showing the bot process is up. If this check fails, stop troubleshooting on Telegram and fall back to the CLI path.

### One bounded Telegram journey

Use the simplest compliant path from the plan:

1. Send `/start`
2. Send one plain-language query: `AI regulation in Europe`

Expected shape:

- `/start` returns the bot welcome/help text.
- The plain-language query returns a short conversational answer.
- The reply may cite a source URL when it uses recent news results.
- Do not expand this Telegram demo into `/analyze`, `/follow`, or notification flows during the outsider run.

### Maintainer-only preflight smoke

This is a maintainer aid, not the outsider primary path.

```bash
uv run python -c 'import asyncio; from interfaces.telegram.handlers import process_message; print(asyncio.run(process_message("AI regulation in Europe")))'
```

Use it only as a quick local smoke before a Telegram demo. If local Anthropic credential noise or another runtime issue appears, do not widen scope on Telegram during the live session; return to the CLI path.

## Deferred Voice

Voice is explicitly deferred and still experimental for demo readiness. It is not part of the demo-ready gate and should not be used as a fallback if the CLI or Telegram path fails.

If someone asks whether voice exists, the accurate answer is yes, but it is outside the first-run demo contract.

Minimum full voice key set:

- `ANTHROPIC_API_KEY`
- `NEWS_API_KEY`
- `LIVEKIT_API_KEY`
- `LIVEKIT_API_SECRET`
- `LIVEKIT_URL`
- `DEEPGRAM_API_KEY`

Extra voice-specific keys beyond the CLI baseline:

- `LIVEKIT_API_KEY`
- `LIVEKIT_API_SECRET`
- `LIVEKIT_URL`
- `DEEPGRAM_API_KEY`

This voice path still depends on `NEWS_API_KEY` because the current worker reaches `NewsAgent.fetch_news()` and then `search_news_api`.

Known limitation to mention honestly: the manual voice follow-up check in `tests/manual/voice_quality_test.md` still lists follow-up prompts such as `Dimmi di più sul primo articolo` as not yet supported or only expected to degrade gracefully.

## Failure Handling

If the CLI demo fails before running, check `.env` first.

- Missing `ANTHROPIC_API_KEY` or `NEWS_API_KEY` will block the CLI demo.
- For the primary path, do not spend time configuring Telegram or voice keys.

If the command starts but ends with a temporary demo failure message, treat it as a runtime or upstream issue rather than a setup expansion prompt. Retry the same command once. If it still fails, stop the live run and switch to the fallback plan below.

For Telegram-specific issues after the CLI path already works, keep the response narrow:

- Confirm the four Telegram keys above are present.
- Re-run `uv run python -m interfaces.telegram.bot` and look for `Starting NewsScout Telegram bot polling...`.
- Check `curl http://localhost:8080/health` once.
- If Telegram still does not come up cleanly, stop there and return to the CLI path rather than expanding troubleshooting live.

## Live Demo Fallbacks

1. Keep the scope narrow. Re-run the same CLI command once rather than switching surfaces.
2. If the environment is missing keys, fix only `ANTHROPIC_API_KEY` and `NEWS_API_KEY` for the outsider demo.
3. If the upstream call is unavailable, explain the intended success output: summary first, then sourced articles, from one CLI command.
4. If Telegram was already prepared but fails, use the bounded Telegram checks above once, then route back to the CLI path.
5. Do not pivot to voice during a first-run outsider demo.
