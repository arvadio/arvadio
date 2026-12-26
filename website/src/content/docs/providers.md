---
title: Choose a model provider
description: Connect Arvadio to hosted or local models through LangChain, including OpenAI, Anthropic, Gemini, Groq and Ollama.
---
Use a model integration that fits your project’s data policy, latency budget and required features. If you already have a configured model, import that object directly.

## 1. Install a LangChain integration

Install the [agents extra](/installation/) and one provider package. Select a supported model ID from your provider. The prefixes below are used by `init_chat_model`.

| Service | Package | CHAT_MODEL format | Configuration |
| --- | --- | --- | --- |
| OpenAI | langchain-openai | `openai:<id>` | OPENAI_API_KEY |
| Anthropic | langchain-anthropic | `anthropic:<id>` | ANTHROPIC_API_KEY |
| Google Gemini | langchain-google-genai | `google_genai:<id>` | GOOGLE_API_KEY |
| Groq | langchain-groq | `groq:<id>` | GROQ_API_KEY |
| Ollama | langchain-ollama | `ollama:<local-tag>` | Running local server and downloaded model |
| AWS Bedrock | langchain-aws | `bedrock_converse:<id>` | Configured AWS identity and region |
| Mistral | langchain-mistralai | `mistralai:<id>` | MISTRAL_API_KEY |

For example, with a running Ollama instance that already has llama3.2 installed, use these shell commands.

**pip environment**

```bash
python -m pip install langchain-ollama
export CHAT_MODEL="ollama:llama3.2"
```

**uv environment**

```bash
uv add langchain-ollama
export CHAT_MODEL="ollama:llama3.2"
```

On PowerShell, use `$env:CHAT_MODEL = "ollama:llama3.2"`. For hosted models, set the corresponding key on the server. Provider calls may incur charges.

## 2. Initialize the model in LangChain

```python title="main.py"
from os import environ
from langchain.chat_models import init_chat_model

model = init_chat_model(environ["CHAT_MODEL"])
```

First test the integration without the UI.

**pip environment**

```bash
python -c "from main import model; print(model.invoke('Reply with ready').text)"
```

**uv environment**

```bash
uv run python -c "from main import model; print(model.invoke('Reply with ready').text)"
```

## 3. Connect Arvadio

```python title="app.py"
import arvadio
from main import model

arvadio.serve(model, title="Model evaluation", stream=True)
```

Run `uv run arvadio run app.py --no-share`. Change CHAT_MODEL and restart to evaluate another integration. For private endpoints, Azure deployments or specialized credentials, construct the provider’s own LangChain model class in main.py.

## Check capabilities

Streaming, structured output and tool calling are independent capabilities. Verify each one you plan to use. For retrieval, configure an embedding model separately. The browser always receives the text selected by your workflow.

[Provider integrations](https://docs.langchain.com/oss/python/integrations/chat) · [Agent tool calls](/langchain/agents/) · [Error codes](/errors/)

## Three examples to try

1. Choose a local Ollama model already installed on your machine and send a greeting.
2. Switch CHAT_MODEL to a hosted integration after installing its provider package. Restart to load the new setting.
3. Send the same short prompt to both models. Compare response time and tool support separately.

## Evaluate another model or endpoint

Qwen and Llama identify model families. Ollama and other inference servers decide which model tags, chat templates and tool formats are available locally. First test a plain answer, then a single schema-bound tool call and a streamed response using the same local runtime. A supported model name alone cannot establish that a server accepts the display schema.

For DeepSeek, Hugging Face, OpenRouter, Cohere or an OpenAI-compatible endpoint, use your provider's maintained SDK or integration. For Azure OpenAI, Amazon Bedrock or Vertex AI, configure the deployment, region and credentials in your application. Arvadio does not provision those services. These names are discovery guidance. Live compatibility remains unverified.

For example, if your existing SDK application already exposes a generator of public text deltas, connect that function directly.

```python
import arvadio
from main import stream_answer

def reply(question):
    for delta in stream_answer(question):
        yield delta

arvadio.serve(reply, stream=True)
```

The example expects strings containing new text only. If the SDK emits whole snapshots, map them using its documented event format. Do not forward reasoning, tool arguments or private tracing payloads as answer text. If the endpoint provides only a final string, return that string once.
