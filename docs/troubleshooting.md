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
