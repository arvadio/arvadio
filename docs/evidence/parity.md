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

## Zero-instruction model runs

The original 100 cases completed with a simple schema, Q4 CPU inference, greedy decoding, no thinking and a 192-token cap. Each model saw the same 40 ordinary and 60 display requests. The SDK offered tools on 20 ordinary turns. Neither model attempted a display on those 40 turns. Functional browser validation of these generated displays remains separate.

| Model | Correct selection | First valid requested display | After deterministic correction |
|---|---:|---:|---:|
| Qwen3 0.6B | 57/100 | 13/60 | 13/60 |
| Qwen3 1.7B | 82/100 | 35/60 | 35/60 |

Both failed the initial gate. The smaller model missed 15 component types, produced 15 malformed envelopes, four incomplete or multiple calls, four validation failures and eight text replies. The larger model had 12 malformed envelopes, seven validation failures and five text replies. Both also missed one German compound chart request because the router did not offer a tool. The revised router recognizes compound chart names. Tool schemas now explain the difference between chart type and style and require flat records. The original scores remain unchanged until a fresh matched run finishes. Hosted providers unverified.

## Native transport checkpoint

The original 50 ms persistence throttle lost the last text on fast completions. The first repair flushed the tail. The revised same-process feed publishes available text before background snapshots and replays recent events, with replacement on overflow. Cross-process streams still use the durable polling path. A failure-handling regression during development caused nine test failures. Restoring the caught exception and flushing pending text on error corrected the failure path.

The first three [ungated observations](native-stream.jsonl) use milliseconds from each route's start. The controlled test independently verified visible text before the second fragment, delivery while a draft write was held, one invocation per route, correct final text and reload. Browser DOM timing measures visible text insertion, not physical display paint. The local model fixture used invoke inside a SQLite graph. Concurrent async generators, interruption, cancellation, overflow and an async two-node graph have separate regressions. A full multi-host rerun on the eventual candidate is pending.

### Does the content match the request?

The first 50 prompts include ten English requests per display type. Compare the actual values and flags with the request using `python scripts/replay_extended.py capture.jsonl`. A missing or invalid response cannot pass this check. The chart check requires both exact branch values, the correct axis mapping and bar type. The table check requires the right branch, confirmed count and pending count. The form check includes field types, labels and required flags.

| Model | Chart | Table | Form |
| --- | ---: | ---: | ---: |
| Qwen3 0.6B | 0/10 | 0/10 | 3/10 |
| Qwen3 1.7B | 10/10 | 0/10 | 2/10 |

These are strict checks. An alternate label can fail even if a human understands the control. The English table responses include missing branch labels and incorrect pending counts. A working filter does not repair missing facts. The remaining languages still need semantic review. The replay uses recorded calls. It does not contact a provider or prove that a different model would generate the same data.

To reproduce interaction checks, run `python scripts/replay_form.py capture.jsonl --captured`. This independently replays all matching, first-pass valid forms, tables and charts through the browser. The tests check field behavior, required validation, confirmation count, row values and filtering, or keyboard access to chart source data on a narrow viewport. Existing corrected-table and original form checks remain separate.

Chromium completed all 48 eligible interaction checks on the recorded initial tool-only runs. Qwen3 0.6B contributed 10 forms and 3 tables. Qwen3 1.7B contributed 18 forms, 5 tables and 12 charts. Every form produced exactly one confirmed submission to the isolated fixture. Charts and tables produced no submissions. The 72 failed display attempts across the two runs are excluded only from this interaction count. They still count against the model selection and first-pass criteria. These checks do not establish authorization guarantees for arbitrary business tools.

## Revised simple tool definitions, 06ee7f8

The paired runs used the same 100 ordered scenarios and pinned local Q4 models as [the previous comparison](checkpoint.md). Greedy decoding, thinking disabled, 192 output tokens, no automated system prompt. No remote provider calls. These runs predate stricter label and row checks.

| Model | Correct selection | First correct valid display | After correction | Unwanted calls on ordinary text | Successful browser checks |
|---|---:|---:|---:|---:|---:|
| Qwen3 0.6B | 78/100 | 32/60 | 32/60 | 0/40 | 29/32 |
| Qwen3 1.7B | 96/100 | 18/60 | 18/60 | 0/40 | 16/18 |

For both runs 20 of 40 ordinary prompts had tools available. Selection counts a matching choice before validating the arguments. The larger model chose more accurately but dropped from 35 to 18 usable displays. The smaller model rose from 13 to 32. Neither clears the initial or final combined gates. Do not extrapolate from Q4 to hosted models.

The smaller model produced 14 wrong components, six validation failures, one incomplete or multiple result, four text answers and three malformed calls on display tasks. The larger model had 38 validation failures, three text answers and one malformed call. Examples include categorical values used as column names, a mapping instead of a list of fields, and axis names missing from chart rows. A brief discriminator can help select a type while leaving the structure of each record underspecified. Changing wording alone did not solve this.

In Chromium, three tables had inconsistent row keys (0.6B trials 82 and 87, 1.7B trial 42). Trial 58 on 1.7B produced duplicate French labels. The simple contract now rejects these ambiguous views before display. Rejection is still a failed generation. The fifth failure was a client defect. Required numeric fields without a default were initialized to zero. The corrected client leaves them empty until answered. The recorded 0.6B trial 43 now blocks empty submission, accepts an explicit number, permits cancellation and sends one confirmation. Reproduce with `python scripts/replay_form.py docs/evidence/required-number.jsonl --required-number`. The original scores above remain unchanged.
