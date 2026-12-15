# Implementation log

M0 • The original six ASGI tests passed. Remove the old launcher and tests as requested. Add a Streamlit keyword path, a process worker and owner-scoped index. Verify real graph turns, activity and pauses before testing crash recovery, publishing guides and building distributions. Risk areas include callback privacy, browser refresh and replayed side effects.

M1–M3 • Verified multi-turn chat and switching, sequential and parallel interrupts, tool callbacks, parallel nodes, CLI and Chromium layouts. The minimal server returned ok. The legacy app, dependencies and tests are removed.

M4 • 16 tests passed including abrupt process exit and SQLite continuation. Next verify optional adapters, error handling and documentation.

M5 • Verified callable progress, tool redaction, separate titles, cancellation, nested async graphs, rate limits, regeneration and JSON persistence. 20 tests passed. Graph regeneration stays disabled to avoid replaying arbitrary side effects.

M6–M7 • Added the guides, CLI documentation, seven examples and packaging files. Next validate strict output and clean installation.

M8 • The replacement suite passed 26 offline tests on Python 3.12. The documentation, versioned guide, source archive and wheel builds succeeded. Release checks still require the external Python matrix, provider integrations and publisher decisions about license and distribution ownership.

## Advanced runtime update

The author confirmed the existing claris distribution. Added async saver support, opt-in graph regeneration, custom state mapping, per-process worker limits, local SQLite execution locks and pagination. Tests cover restart, forks, custom schemas and contention. Multi-host orchestration is outside this local worker implementation.

## 0.4

Added explicit personal discovery through the attached saver or connection, live sidebar search and pins, prompt suggestions, Rich terminal output and per-project launch configuration. Chromium verified an imported legacy chat with a real SQLite database, a second turn, refresh, pinning and mobile layout. The Groq guide uses a fake provider during automated testing.
