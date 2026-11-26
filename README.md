# sc6117 · Track 2 Startup Validator

The code lives in [`startup_validator/`](startup_validator/README.md): compulsory modules M1–M5 plus the
optional M9 (landing page) and M10 (pitch output). The LLM provider is configurable (Gemini by default,
OpenAI later via `SV_PROVIDER=openai`).

```bash
uv sync
cd startup_validator && cp .env.example .env   # add GEMINI_API_KEY
uv run python -m unittest discover -s tests     # offline tests
uv run python run.py --help
uv run streamlit run app.py
```

`startup_validator.zip` is the original starting code, kept for reference.
