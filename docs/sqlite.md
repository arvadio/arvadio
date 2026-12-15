# Restore existing SQLite conversations

Your compiled graph already has a checkpointer. Claris supplies the selected thread ID and calls the graph’s state and streaming methods. The separate sidebar index starts empty because an existing SQLite thread ID carries no browser ownership information.

## Import your personal database

Use this only on a trusted single-user machine with a database containing only your conversations. Back up the database first. Keep the original working directory if your database filename is relative.

1. In main.py use a synchronous LangGraph SqliteSaver with a SQLite connection opened with `check_same_thread=False`. Keep the existing database path. Export the compiled graph as app.
2. In ui.py import app from main and call `claris.serve(agent=app, title="My Chatbot", stream_nodes=["chat"])`. Substitute your actual node name or omit stream_nodes to receive every public model stream.
3. Run the following once from the project folder.

```bash
claris run ui.py --import-sqlite
```

The first browser to open the private server receives the imported index. Check the newest conversation and send another message. Claris continues on the original thread. The importer reads root checkpoint IDs and derives titles from the first human message. It leaves the original checkpoints intact. If there are no conversations, confirm that main.py opens the intended database.

For subsequent launches use `claris run ui.py`. Keep the same browser profile, host, port and index location. Import runs once per index. Deleting a conversation removes its sidebar entry and leaves the checkpoint data in place.

## Storage and access

The default index is a SQLite file under .claris. Set storage to a separate persistent index path if you intend to move the application. Never point storage at your model's checkpoint file. The import flag refuses LAN launches and shared indexes. Do not use it behind a proxy, on a public server or for databases with other users' data.

The node filter applies to live tokens. Use history_mapper to control the final transcript if the graph saves internal messages. See [graph integration](langgraph.md).
