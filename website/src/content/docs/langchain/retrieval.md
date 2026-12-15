---
title: "Retrievers and documents"
description: "Connect a retriever and select exactly which document fields can be shown to the user."
---
Connect a retriever and select exactly which document fields can be shown to the user.

## Run the example

Enter `shipping` to see the shipping policy. Enter `warranty` to test the empty result.

```python title="app.py"
import arvadio
from langchain_core.documents import Document
from langchain_core.retrievers import BaseRetriever

class Handbook(BaseRetriever):
    def _get_relevant_documents(self, query: str, *, run_manager):
        docs = [
            Document(page_content="Shipping takes two days."),
            Document(page_content="Returns are accepted for 30 days."),
        ]
        return [d for d in docs if query.lower() in d.page_content.lower()]

def excerpts(docs):
    return "\n\n".join(d.page_content for d in docs) or "No matching policy."

arvadio.serve(Handbook(), output_mapper=excerpts, title="Handbook")
```

## Use a vector store

If your application already builds a vector store, replace Handbook() with its retriever. Limit results and enforce document access in your retrieval layer.

```python
retriever = vector_store.as_retriever(search_kwargs={"k": 4})
arvadio.serve(retriever, output_mapper=excerpts)
```

For retrieval-augmented generation, pass the selected documents through a prompt and model before returning the answer. Loaders, splitters and embeddings prepare the index outside the conversation request.

## Next steps

[Chains](/langchain/chains/) · [LangChain retrieval](https://docs.langchain.com/oss/python/langchain/retrieval)
