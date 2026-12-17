# Developer ownership and response parity

This release gate supersedes earlier automatic display instructions. Baselines through b03e4eb included extra UI instructions when tools were offered. They are historical results and cannot validate the revised architecture.

## Predeclared rubric

For the revised local tool-only benchmark retain all 100 ordered cases, Q4 checkpoints, tokenizer, greedy decoding, no thinking and 192 generated tokens. Measure selection including text, first-pass schema validity among requested displays, correct and valid, correction, false activation, token use, latency and cap hits separately. Initial thresholds remain 90% with at least 30 trials per configuration. Final targets remain at least 95% selection and first-pass validity on a larger, varied suite. No duplicate or unauthorized business actions are acceptable.

For parity compare the same model, history, settings, prompt and equivalent tools with and without Arvadio. Deterministic request mutation or loss of valid text fails immediately. For live pairs grade adherence, relevance, completeness and helpfulness from 0 (missing or wrong) to 2 (fully met) per axis. Record unsupported claims, unwarranted refusals, truncation and tool errors separately. Flag a drop of one point on any axis in repeated pairs or a five percentage point increase in unexplained failures for investigation. Do not infer equivalence from small samples. An honest lack of live news access is appropriate. A response that also offers a useful alternative scores higher for helpfulness. Do not score fabricated news as helpful.

The reported India-news comparison lacks the exact installed release, paired request payloads, history, sampling settings and raw responses. Its cause is unresolved. No hosted calls are authorized.

## SQLite reproduction | development

The supplied workflow omits generative UI. Both entry points default to off. The compiled graph owns its chat model, model parameters and SqliteSaver. No model replacement or display binding occurred in the tested default path. The terminal passed thread 1 and included a greeting. Arvadio selects an existing ID or allocates a new ID for a new thread. The original browser ID and SQLite contents are unknown.

Run `python -m pytest tests/test_server.py -k news_graph_parity`. The test compares native messages streaming to the server's LangGraph v2 messages, values and custom events with subgraphs and callbacks. Both chat nodes call invoke. The real ChatGroq SDK used a mock transport, never Groq. Requests matched exactly within each pair, including stream=true, no system role, no tools and the SDK's default temperature 0.7. Node inputs, model outputs, checkpoint messages, final chat and reassembled text matched for fresh and backed-up SQLite histories. Four model requests for four turns. Initial failure before the fix: only the first fragment reached SSE despite the complete checkpoint. The 50 ms partial write throttle dropped its tail on completion. This explains incomplete event streams. It cannot by itself explain the reported shorter, differently worded refusal. The original provider response and browser execution remain unverified.

With the inference benchmark dependencies and pinned SmolLM2 assets, run `PYTHONPATH=.:src python scripts/news_parity.py /path/to/model 3`. The mock transport uses the actual request messages for local CPU inference, greedy decoding up to 128 tokens. The request's Groq model name identifies only the SDK envelope. Six pairs matched, three per history. Outputs differed across histories and made ungrounded current-events claims. Deterministic repetition measures preservation, not provider sampling or news quality. No web retrieval tool was configured.

## Progress by addendum section

- Zero 1–5 partial. Removed generated system text, appended instructions, synthetic retry requests and the file-only summary request. Explicit retry consent required. Provider schema and wrapper coverage remains open.
- Zero 6 implemented. Catalog-aware startup text and standard prompt CLI, mode and narrow-width tests. Native Windows and full policy and custom catalog matrix pending.
- Zero 7–8 partial. SQLite investigation above. Additional cancellation, browser and cross-framework transport coverage in progress.
- Zero 9–12 partial. Revised tool-only runs in progress. Full diagnostic and parity matrix, thresholds and hosted models remain open.
- Zero 13 partial. Migration, CLI, troubleshooting and README updated. Zero 14–15 pending final review.
- SEO 1–5 and 16–21 partial. Local homepage title changed from Arvadio - Build beyond the prototype. to Arvadio — AI Agent Development Toolkit. Preserved the slogan. Deployment checks, external recrawl, package metadata publication and search appearance remain separate.
- SEO 6–15 and 22–25 partial. Added generated local lookup alongside Pagefind. Node smoke corpus covers 157 catalog keys and 22 variants. Chromium at 375 and 1280 px exercises pasted synthetic errors and correction opt-out. Complete exact-error inventory, held-out accuracy, accessibility and external monitoring remain open. SEO 26–27 evidence review pending.
- Baseline verification before the native transport revision: 304 passed, two warnings, disposable PostgreSQL. Browser smoke passed for streaming, reload, cancellation, forms and motion. Local site check passed for 57 HTML pages. Neither the 90% nor the 95% model gate is established. No release approval.
