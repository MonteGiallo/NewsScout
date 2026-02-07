## Setup

1. Clone the repository:
```bash
git clone https://github.com/Montegiallo/NewsScout.git
cd NewsScout
```

2. Create virtual environment:
```bash
uv venv
source .venv/bin/activate  # Su Windows: .venv\Scripts\activate
```

3. Install dependencies:
```bash
uv sync
```

4. Configure API keys:
```bash
cp .env.example .env
# Edit .env and add your real API keys
```

5. Get your API keys:
- Anthropic: https://console.anthropic.com/
- NewsAPI: https://newsapi.org/register

6. Run the CLI:
```bash
uv run src/cli.py
```
