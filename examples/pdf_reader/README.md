# Policy reader

Use Python 3.11–3.14. In an empty folder containing these two Python files, run:

```bash
uv init --bare
uv add "arvadio @ git+https://github.com/arvadio/arvadio.git@main" pypdf langchain langchain-openai langchain-text-splitters numpy
export CHAT_MODEL=openai:gpt-4.1-mini
export EMBEDDING_MODEL=openai:text-embedding-3-small
uv run arvadio run app.py --no-share
```

Set OPENAI_API_KEY in your environment before launching. Attach a text-based PDF and ask a question. The configured providers receive document text and questions and may charge for processing. The in-memory index is rebuilt per message. Only use trusted files. See https://arvadio.github.io/langchain/uploads/ for other providers and architecture notes.
