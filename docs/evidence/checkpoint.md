# V3 development checkpoint

Release blocked pending final validation and explicit review. Initial target 90%, final target 95% for both selection and first-pass validity. Any duplicate or unauthorized action fails the gate. Hosted providers remain unverified. No API spend.

## Reproduce the matched model comparison

Use the versions and 0.6B checkpoint in [the validation record](v3.md). For the 1.7B model use onnx-community/Qwen3-1.7B-ONNX revision 3231b522c6e703b2f9b3cd8ea27426a1289a02f2. Store onnx/model_q4.onnx at the root of the model directory with tokenizer.json and tokenizer_config.json. Both models use the same tokenizer hashes, Q4 format, greedy decoding, thinking off, 192-token cap, two inference threads and the original 100 scenarios.

```sh
baseline=$(mktemp -d)
git archive a522469 src | tar -x -C "$baseline"
PYTHONPATH="$baseline/src" python scripts/model_contract.py /path/to/qwen17 simple --large --extended --resume qwen17-baseline.jsonl
python scripts/score_display.py --extended qwen17-baseline.jsonl
PYTHONPATH="$baseline/src" python scripts/replay_extended.py qwen17-baseline.jsonl
```

Rerunning the capture command checks each completed prompt, model size, catalog and input digest before continuing. Never concatenate partial runs or compare a different prompt set as a model improvement. A separate 30-case follow-up evaluates updated language routing using `--followup` in place of `--extended`. Its tasks differ from the baseline.

## Observed failure boundaries

The 50 first-pass failures in the original 100 break down as follows.

- 16 requests never received a tool. This is a framework routing failure. The auto keyword matcher missed several language variants. Ten new independent routing examples reproduced missing tools before the change and passed afterwards. This only proves exposure.
- 6 requests received tools and returned text. The model sometimes wrote pseudo-tool JSON or Markdown instead of issuing a call. Parsing arbitrary text as a trusted action would be unsafe.
- 9 malformed calls and 2 incomplete or multiple envelopes failed selection. The token budget and provider format are possible contributors. A truncated response must never trigger execution.
- 9 chart requests selected a table and one selected an unsupported type. The simple schema exposes neighboring types and unrelated fields together. This confounds model ability with framework design.
- 7 selected the right type but failed validation. Three had redundant table chart hints, four had invalid shapes, forbidden fields or missing required data. The correction recovered only those three tables. No retry may manufacture missing values.
- 3 of the 10 accepted forms failed the semantic checks. All 10 passed actual Chromium control, cancellation and confirmation tests. Control correctness cannot compensate for missing requirements.

## Endurance investigation

At 19:52:42 and 20:54:39 UTC on 16 December 2026, nginx 1.31.11 logged connection reset while reading headers from API replica 1 then replica 2 on POST /api/run. PostgreSQL retained two empty chats created at those seconds with zero associated runs. No replica restart was observed. This supports failure before durable admission. No packet capture was available to prove why the peer reset.

[NGINX upstream documentation](https://nginx.org/en/docs/http/ngx_http_upstream_module.html#keepalive) describes default upstream reuse since 1.29.7. Reusing an idle connection near Uvicorn's five-second expiry is one hypothesis. The next cluster fixture retires cached connections after two seconds. The original running trial keeps its existing configuration. Do not attribute changes to that mitigation until a matched repeat. Never allow the proxy to blindly replay non-idempotent actions.

The Chromium regression in scripts/browser_smoke.py initially timed out on a synthetic pre-admission 502. The first post-change attempt also uncovered a test callback parameter shadowed by Playwright's request argument. Using keyword-only captured values fixed that test harness bug. Both pre- and post-admission cases passed with the original body and key, two attempts and one distinct execution. This tests the browser recovery path. The existing Locust client still counts every raw 502 as a failure.

Replay the recorded forms with `python scripts/replay_form.py docs/evidence/extended.jsonl --extended`. The integrated suite passed 278 tests locally on Python 3.12 with PostgreSQL 16. See the separate CI run for cross-version results.

## Candidate protocol

The updated simple schema narrows unambiguous requests to the named type and the allowed controls it needs. Mixed requests retain multiple choices. The tool description includes examples only for available types. A single chart requires both axis names, and every data array must contain at least one nonempty record. This reduces invalid options without relying on a provider or changing the default compact mode.

`python scripts/check_display_schemas.py` requires jsonschema 4.x. It verifies three examples through Draft 2020-12 and the backend, then checks nine invalid payloads. With the appropriate source checkout on PYTHONPATH, run `python scripts/audit_display.py capture.jsonl` to separate offered tools, text attempts, display selection, first-pass validity, correct results after correction and failure trial numbers. It rejects missing or reordered cases. The baseline has 14 responses at the generation cap. Reaching the cap alone does not establish truncation as the cause of a failure.

For the candidate, use the same model commands without the baseline PYTHONPATH override. Use a different output filename per model and SDK revision. For 0.6B omit `--large`. CPU-only testing has four shared CPU cores and a 32 GiB memory limit. The model comparisons and the endurance workload share this host. Both latency and resource measurements may reflect contention. Model capture times are unsuitable for comparing provider speed.

## Secondary model input

Four negative tests reproduced invalid projection handling. An empty string or whitespace reached the provider, oversized strings were silently truncated, and a non-string caused an unrelated slicing exception. All four now skip the optional provider with UI03 and keep the primary reply. A fifth test verifies that only the chosen aggregate reaches the secondary user message. The legacy excerpt path retains the 2,000/4,000 character limits and now reports truncation.

## Language follow-up

[All 30 new prompts and model responses](language-followup.jsonl) were captured on the language routing change represented by e30c757, before focused schemas. Run `python scripts/score_display.py docs/evidence/language-followup.jsonl` to reproduce first-pass counts. The inference process started before the runner added model identifiers and prompt digests. It used Qwen3-0.6B Q4, two inference threads and the same 192-token budget. These are different prompts from the 100-case baseline.

All 24 display requests received a tool. The model picked the requested component on 9/24. Six of six text cases avoided tool calls, giving 15/30 correct selections in total. Only 3/24 displays passed on the first attempt, all forms. The same three passed after the optional table correction. No additional outputs were recovered. Tool exposure is insufficient to establish a correct answer. This trial failed the 90% initial target. The 95% final gate remains open.

Chromium replayed all three recovered tables with `python scripts/replay_form.py docs/evidence/extended.jsonl --tables`. The first run failed to find a stable accessible column name because sort glyphs were part of the name. The header now exposes ordering via aria-sort and hides the decorative glyph. All three passed exact cell comparisons, numeric sorting, filtering, empty state and reset without a submission. The ten form checks and these three tables are recorded-output replays. There were zero valid charts in the original batch, so it provides no evidence of chart functionality.

## Gateway regression

Run `python scripts/proxy_reset.py` on Linux with Docker, OpenSSL and httpx. The script creates two loopback HTTP replicas and a disposable TLS proxy using the cluster fixture. A forced TCP reset reproduced the original nginx “Connection reset by peer” log while reading response headers. Nginx returned 502, passed the failed POST upstream exactly once and delivered the next request successfully. The test also confirmed reuse on warm connections and retirement of a socket after 2.5 seconds idle with the revised configuration. This demonstrates the failure boundary and the configured timeout behavior. It does not prove that idle reuse caused either spontaneous reset.

## Source checkpoints

| Source | Evidence |
| --- | --- |
| a522469 | Original 100 prompts and Qwen3-0.6B responses. Use this SDK with both models for the matched baseline. |
| e30c757 | Language follow-up and keyed gateway recovery. |
| 79f7fc0 | Candidate for both matched model runs. Only compare complete 100-case captures. |
| be01bfc | Secondary projection checks, recovered table interactions and stable accessible names. |
| 07ea90a | Two-turn factory checks for Pydantic AI, LlamaIndex and OpenAI Agents. |

This work is still under validation. The release process requires a separate review and approval.

## Conditional form controls

The initial regression accepted hidden input submitted under an invisible parent and accepted compact and ISO week dates that the browser could not display. The server now computes the reachable field set before applying submission checks. Conditional draft values can be saved without sending them to the agent. A Chromium test typed a draft, hid its parent, checked the review and asserted the exact outgoing action. All 42 tests in tests/test_interactive.py passed. Optional empty dates and valid leap days remain supported.

## Generation limits

A provider can return syntactically valid tool arguments even if generation stopped mid-application. Four provider metadata variants reproduced acceptance of truncated preview HTML. The display boundary now withholds the component on a reported output limit. A compiled LangGraph with an in-memory checkpointer retained the primary text, marked the limit, emitted no UI creation event, exposed no surface and invoked the node once. The complete control still rendered. This cannot detect a provider that silently truncates without stop metadata.

## Preliminary paired comparison

These are the first 30 consecutive prompts of the original 100, all in English. They include 12 text and 18 display requests. This subset is diagnostic only. It cannot replace the complete multilingual evaluation or satisfy either release gate.

| Model and source | Correct selection overall | Correct display selection | First valid and correct | After correction | False text activations |
| --- | ---: | ---: | ---: | ---: | ---: |
| Qwen3-0.6B a522469 | 21/30 | 9/18 | 6/18 | 8/18 | 0/12 |
| Qwen3-1.7B a522469 | 30/30 | 18/18 | 13/18 | 13/18 | 0/12 |
| Qwen3-0.6B 79f7fc0 | 18/30 | 6/18 | 6/18 | 6/18 | 0/12 |

Same tokenizer and prompt template, greedy decoding, 192 generated tokens. Model size affected results even when the schema was fixed. Correct routing did not guarantee valid charts. For example, the larger model emitted axis names inside the records and encoded counts as strings in trial 6. Trial 1 produced a valid chart from supplied prior messages. [Its raw record](recorded-branch-chart.jsonl) passed a Chromium replay checking North 0 and South 51, keyboard access to chart values and 360px layout.

The focused schema candidate regressed on this subset. In trial 1 the smaller model used bar as a component type and copied the Friday count from the tool description instead of using the supplied clinic counts. The backend rejected that output. Current development code keeps only discriminator examples in descriptions. The same complete positive and negative examples are checked offline, including an assertion that an incomplete discriminator alone is invalid. This removes the sample facts from prompts. The effect on live accuracy is unverified. Do not combine results from these revisions.

## Endurance storage finding

At about 185,000 chat deletions, PostgreSQL estimated 184,721 live rows and 26,869,760 bytes in hidden_threads. Almost all accumulated storage was a list of IDs used to suppress reimport of deleted graph checkpoints. Plain functions have no such history to rediscover. New deletions without an attached checkpointer no longer insert these IDs. The existing trial and all previous IDs were left untouched. A plain SQLite regression first retained 20/20 IDs, and the PostgreSQL regression retained the first deleted ID. Both passed after the change. The 26-test cluster, operations and import suite also checked that deleted graph history stays suppressed on reimport. A matched long-duration run of the updated version is pending.

## Stream wake-ups and application verification

A slow reader previously received one event-loop callback per published frame. The producer also checked for loop shutdown separately from scheduling the callback. The new transport coalesces outstanding notifications per reader and removes a closed reader if scheduling fails. The ordered frame queue and cumulative overflow snapshot are separate from notification scheduling. Run `tests/test_native_stream.py` for the closed-loop and 200-frame burst cases.

A local run of `python scripts/native_stream.py` held back persistence and the next model chunk. The browser saw the first update before either gate opened. First native chunk 69.5 ms, served model chunk 175.9 ms, first browser DOM update 378.3 ms, completion 744.2 ms. These are separate clocks under synthetic gates on a shared CPU. Use the ungated measurements for performance comparisons. The debug-only STREAM record measures server text observations, not network delivery.

The model study exposed schema-valid but incorrect values. The optional synchronous `Display.verify_display` checks a copy of the proposed tree after structural checks and any repair. Run the inventory cases in `tests/test_ui_tools.py` to compare a correct and incorrect stock count through a checkpointed graph and HTTP. Both preserve text and run the node once. This rejection path does not count as model recovery or improve the recorded model score. No check is installed by default.

The ongoing endurance run uses the earlier 06ee7f8 snapshot. Its results cannot certify these changes. Hosted parity, release thresholds and final approval remain open.
