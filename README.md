# NewsScout

AI-powered news aggregator built with Anthropic's Claude SDK.

## Features

- 🔍 **Autonomous News Search** - Claude uses tool calling to search external news APIs
- ⚡ **Streaming Responses** - Real-time progressive text generation
- 💬 **Multi-turn Conversations** - Maintains context across queries
- 🛡️ **Error Handling** - Graceful degradation when APIs fail
- 🧪 **Mock-first Development** - Test without consuming API quotas

## Tech Stack

- **LLM:** Anthropic Claude (Haiku 4.5 for development, Sonnet 4.5 for production)
- **News API:** NewsAPI.org
- **Package Manager:** uv
- **Python:** 3.12+

## Setup
```bash
# Clone repo
git clone https://github.com/Montegiallo/NewsScout.git
cd NewsScout

# Create virtual environment
uv venv

# Install dependencies
uv sync

# Configure API keys
cp .env.example .env
# Edit .env with your keys:
# ANTHROPIC_API_KEY=your-key
# NEWSAPI_KEY=your-key
```

## Usage
```bash
# Interactive CLI
uv run python scripts/newsscout_cli.py

# Run tests
uv run python tests/test_fetcher.py
```

## Project Structure
```
newsscout/
├── newsscout/          # Core package
│   └── components/     # Modular components
├── tests/              # Test suite
├── scripts/            # Demo scripts
└── .env                # API keys (not tracked)
```

## Development Status

🚧 **In Development** - Learning project for Anthropic SDK mastery

**Completed:**
- ✅ Tool use implementation
- ✅ Streaming responses
- ✅ Multi-turn conversations
- ✅ NewsAPI integration

**Roadmap:**
- ⏳ Prompt caching
- ⏳ Batch processing
- ⏳ MCP integration
- ⏳ Web UI

## License

MIT (or your choice)
