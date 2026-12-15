# Arvadio 0.8.0

- Share development chats with temporary LAN and Cloudflare links. Use --no-share for private apps.
- Add file_mapper and UploadedFile for turn-scoped PDF and text retrieval.
- Add first LangChain and LangGraph projects, a PDF guide and a framework comparison.

# Arvadio 0.7.0

- Show live tool progress, actionable failure codes and matching server run IDs.
- Add local CLI diagnostics and readable provider and graph errors.
- Replace browser prompts with accessible conversation dialogs and streamline the composer.
- Separate LangChain and LangGraph workflows from Arvadio in the guides. Add the Dispatch sample, provider selection and error reference.

# Arvadio 0.6.0

- Map custom runnable inputs and format final structured outputs with input_mapper and output_mapper.
- Pass server-side runtime context into compiled graphs.
- Test runnable examples in the root-domain documentation.

# Arvadio 0.5.0

- Run a FastAPI app with Uvicorn, or embed it using `arvadio.create_app`.
- Stream replies over SSE to a bundled React and assistant-ui interface.
- Reopen personal LangGraph checkpoints without tying them to a browser profile.
- Detect model output limits and offer continuation on checkpointed graphs.
- Publish a searchable Astro Starlight guide.
