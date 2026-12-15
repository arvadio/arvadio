# Design decisions

Claris 0.2 is an update to the author’s existing PyPI project. The distribution, Python import and command are all named claris.

Verified with Python 3.12.14, Streamlit 1.68.0, LangChain 1.7.0, langchain-core 1.9.5 and LangGraph 1.3.3. Use the documented v2 stream envelope for messages, custom and values, plus callback run IDs for nested activity. Keep graph construction in an importable module or cached factory so script reruns do not replace the saver. Use one process per app. A SQLite index and a process-local lock coordinate execution. Graph messages remain in the supplied saver. Browser storage holds a random anonymous identifier. Authenticated subjects take precedence.

## Boundaries

Python 3.11 introduced asyncio.Runner, used to give each async stream its own worker loop. The initial tested lower bounds correspond to the installed framework versions. CI covers minimum and latest versions separately. Script execution starts on browser connection, so syntax errors are checked up front and import failures are reported by Streamlit when the script loads.

Debug output includes stack frame names and line numbers. The process retains the original exception for inspection while suppressing arbitrary exception messages and local variables in the UI. Regeneration is opt-in. A graph fork can repeat external effects, so only enable it for repeatable final nodes. Additional JSON storage targets small single-process demos. Tool details require a redactor because no general pattern detects all private data.

## Chat presentation

The launcher sets the dark palette and minimal toolbar through Streamlit configuration. A small stylesheet in appearance.py also adjusts composer, header and sidebar elements using Streamlit selectors tested on 1.68.0. Run the Chromium smoke test after upgrading Streamlit. User text is escaped and model replies use Markdown. The clipboard component receives plain data separately from its code.

The UI does not link arbitrary SQLite threads to a browser by default. The private import flag is an explicit migration for personal installations. It reads thread IDs from the synchronous LangGraph SQLite saver schema and retrieves each transcript through the graph state API.
