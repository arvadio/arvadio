# Troubleshooting

| Symptom | Check |
|---|---|
| A Python script prints launch advice | Use claris run with the script path |
| Import fails after the server starts | Streamlit loads scripts when a browser connects. Check the server terminal and active environment |
| No memory between turns | Supply an already compiled graph with a saver and a messages reducer. Cache its factory |
| Empty response | Return a public assistant message or a supported runnable shape |
| Tool failed | Expand activity, check the failed tool and verify its credentials outside the chat |
| Resume absent | Check whether the saver still reports pending work. Preserve the original identity and paths |
| SQLite error | Check permissions and allow the saver connection to run on a worker thread |
| A submission is refused | Wait for the running job or rate window, then refresh to read the current execution |

Use debug=True only in a private environment. It reports the exception class and stack locations without exception bodies. To report a bug include the Python and dependency versions, a minimal offline graph, the last status and sanitized steps to reproduce.

## My earlier chats are missing

Claris links personal history to the original browser profile or signed-in identity. Your graph still uses its configured database. If you see “Your earlier chats aren’t available in this window”, Claris has stopped automatic import to protect those conversations.

1. Use your usual browser profile and the same port you used before. If you used a regular window, leave private browsing.
2. Try the alternate address on the page. Browsers store separate site data for `http://localhost:8501` and `http://127.0.0.1:8501`.
3. Choose **Continue with separate chats** to start a conversation here. This profile can revisit its own chats. The original profile keeps its history.

If you cleared your browser data, Claris cannot automatically recover the old anonymous identity. Keep your graph database and the `.claris` directory intact. Separate chats use the same graph and database with separate conversation lists. Use personal import only with a single person's database.

## Browser startup messages

If an older Claris version shows “Opening in existing browser session” or “zygote … Broken pipe” and the page opens, the browser emitted those messages during launch. You can open the printed local address yourself with automatic opening disabled.

```bash
uv run claris run app.py --no-browser
```

If the port is busy, check whether your app is already running there. Stop your previous server with Ctrl+C before restarting to keep the same browser address.
