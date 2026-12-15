# Claris

**The application framework for AI workflows.**

Give a compiled graph a chat interface while keeping control of its tools, model and checkpoints. Streamlit renders the conversation. LangChain sends activity callbacks. LangGraph records state at execution boundaries.

Start with [installation](installation.md) and try the [offline chat](quickstart.md). For longer jobs, review [recovery](recovery.md) before adding any tool that changes external data.

Claris supplies the interface and a process-local worker. You supply model access, hosting and access control. There is no provider requirement for the examples.
