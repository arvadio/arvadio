# Dispatch · Track a sample shipment

Open a terminal in the folder containing `main.py` and `app.py`. Use Python 3.11–3.14. The three order records are local, so you can run the example without model credentials.

## Run with pip

In an activated virtual environment, run

```bash
python -m pip install "arvadio>=0.9,<0.10"
arvadio run app.py --no-share
```

## Run with uv

In a standalone copy of the example, run

```bash
uv init --bare
uv add "arvadio>=0.9,<0.10"
uv run arvadio run app.py --no-share
```

Skip initialization in an existing uv project. If you're contributing from the repository with an editable install, just run `arvadio run app.py --no-share` from this folder.

## Try three messages

- `Where is B225?` returns **In transit** and the latest scan.
- `Z999` has the right format but no matching shipment.
- `Track my order` prompts you for the missing ID.

Change the `SHIPMENTS` dictionary in `main.py` to add a record. Restart the server to load it. Change the suggested messages in `app.py` to give the new record a button. When moving to a real database, restrict the lookup to orders the authenticated customer can access.
