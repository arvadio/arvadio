# Ask a question about a policy

Extract this example and open the folder containing `main.py` and `app.py`. Use Python 3.11–3.14. The sample sends document text to an embedding provider and matching passages and questions to a chat model. Both services may charge for usage. Start with a short, nonconfidential document.

## Install dependencies

In an activated virtual environment, run

```bash
python -m pip install "arvadio>=0.9,<0.10" pypdf langchain langchain-openai langchain-text-splitters numpy
```

Or run `uv init --bare` in a standalone folder, then

```bash
uv add "arvadio>=0.9,<0.10" pypdf langchain langchain-openai langchain-text-splitters numpy
```

## Choose models and start the app

The following example uses OpenAI. Set `OPENAI_API_KEY` securely in your environment, then select models available to your account. In Bash or Zsh, run

```bash
export CHAT_MODEL=openai:gpt-4.1-mini
export EMBEDDING_MODEL=openai:text-embedding-3-small
```

In PowerShell, use `$env:CHAT_MODEL="openai:gpt-4.1-mini"` and `$env:EMBEDDING_MODEL="openai:text-embedding-3-small"`. For another provider, install its LangChain integration and set its credentials and model names. See [provider setup](https://arvadio.github.io/providers/).

Run `arvadio run app.py --no-share` or `uv run arvadio run app.py --no-share`.

## Check the answer against your source

Attach a text file containing “Returns are accepted for 14 days.” Ask “How long do I have to return an item?” Check the answer against the file. Then try a text-based PDF. Scanned pages need OCR first.

The `retrieve` function in `main.py` splits the upload, builds an in-memory index and retrieves up to three passages. Attach the file again for a new question. For a persistent collection, adapt [the retrieval guide](https://arvadio.github.io/langchain/rag/) and scope the index to the signed-in user's permissions.
