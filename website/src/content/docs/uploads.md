---
title: "File uploads"
description: "Accept a CSV attachment in Python without hardcoding a local path or sending the file to a model."
---
Accept a CSV attachment in Python without hardcoding a local path or sending the file to a model.

## Try it locally

Use [Python 3.11–3.14 with Arvadio installed](/installation/). This example runs locally without a provider account.

```python title="app.py"
import csv
import io
import arvadio

def summarize(question, files):
    rows = []
    for upload in files:
        if not upload.name.lower().endswith(".csv"):
            return "Choose a CSV file."
        records = csv.DictReader(io.StringIO(upload.data.decode("utf-8-sig")))
        rows.append(f"{upload.name} contains {sum(1 for _ in records)} records.")
    return " ".join(rows)

def answer(value):
    return value

arvadio.serve(answer, file_mapper=summarize)
```

```bash
arvadio run app.py --no-share
```

## Check the result

Attach a UTF-8 file called `items.csv` containing these three lines and send **Count records**. Expect two records.

```csv
sku,units
T12,12
T13,3
```

## How it works

For a turn with attachments the mapper receives the question and a tuple of UploadedFile objects. Its return value becomes the agent input. For a plain text turn the function receives the normal input. Arvadio does not choose an embedding model or build a permanent index here.

## If it fails

Check the file encoding and header row. Treat filenames and contents as untrusted input. Do not use filenames as server paths. Store an authorized document identifier yourself for later retrieval.

## Next steps

[PDF retrieval and embeddings](/langchain/uploads/) · [Retrieval tools](/langchain/rag/)
