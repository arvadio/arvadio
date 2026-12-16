---
title: "Retrievers and documents"
description: Retrieve handbook passages and show their sources in Arvadio using a LangChain retriever.
---
Provide searchable handbook excerpts with their source names. The same display function accepts documents from an existing vector-store retriever.

This example runs locally without a model account.

## 1. Build with LangChain

Save this as `main.py`.

```python title="main.py"
from langchain_core.documents import Document
from langchain_core.retrievers import BaseRetriever

class Handbook(BaseRetriever):
    def _get_relevant_documents(self, query: str, *, run_manager):
        entries = [
            ("Shipping", "Shipping takes two days."),
            ("Returns", "Returns are accepted for 30 days."),
        ]
        return [
            Document(page_content=body, metadata={"source": name})
            for name, body in entries if query.strip().lower() in body.lower()
        ]

retriever = Handbook()

def excerpts(docs):
    return "\n\n".join(
        f"**{doc.metadata.get('source', 'Handbook')}** · {doc.page_content}"
        for doc in docs[:4]
    ) or "No matching policy."
```

For a prebuilt vector index, replace the Handbook instance with your own store’s retriever.

```python
retriever = vector_store.as_retriever(search_kwargs={"k": 4})
```

## 2. Show passages from the index

A retriever returns documents. Use `output_mapper=excerpts` to choose which fields a reader sees in chat. Save `app.py` beside `main.py`.

```python title="app.py"
import arvadio
from main import retriever, excerpts

arvadio.serve(retriever, output_mapper=excerpts, title="Policy search")
```

## 3. Check the result

**pip environment**

```bash
arvadio run app.py --no-share
```

**uv environment**

```bash
uv run arvadio run app.py --no-share
```

Enter `shipping`, then `warranty`. The first answer contains a source and a policy. The second says there is no match.

## Before deployment

Apply access restrictions before retrieval. Index documents outside the request path. Use [retrieval-augmented generation](/langchain/rag/) when readers need synthesized answers.

[Browse project examples](/examples/) · [Find an error](/errors/) · [Python reference](/reference/)

## Three examples to try

1. Enter shipping to find the matching policy sentence.
2. Enter SHIPPING to check case normalization.
3. Enter a made-up word such as zqx. Inspect the empty match path before adding any generative model.
