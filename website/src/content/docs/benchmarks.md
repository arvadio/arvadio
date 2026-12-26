---
title: AI application benchmarks
description: Reproduce Arvadio 0.11.0 load, spike, recovery and real CPU inference tests. Download latency distributions, failure counts and resource measurements.
---
How much traffic can one Arvadio installation handle? This page separates two questions. The load test measures request handling and storage with a predictable reply. The inference test measures the time to receive a real model response on three Python stacks.

[Download the measurements](/benchmarks-0.11.0.zip) · [Test scripts](https://github.com/arvadio/arvadio/tree/main/scripts) · [Deployment guide](/deployment/)

## Traffic and failures

Each test started with a fresh PostgreSQL database and new processes. The ramp reached its target in about 10 seconds. The spike started 100 users in one second. Locust scheduled 60 seconds per test including the ramp and allowed active requests up to 40 seconds to finish. Percentiles include failed requests. All times are in milliseconds.

| Run | Requests | Failures | Rate | p50 ms | p95 ms | p99 ms | SSE p95 ms |
|---|---:|---:|---:|---:|---:|---:|---:|
| 100-ramp | 3,550 | 0 | 0.00% | 11 | 280 | 430 | 430 |
| 100-spike | 3,720 | 0 | 0.00% | 13 | 430 | 1300 | 1300 |
| 1000-first | 14,444 | 1,039 | 7.19% | 1200 | 9500 | 15000 | 7100 |
| 1000-repeat | 14,138 | 399 | 2.82% | 2100 | 7100 | 8500 | 8600 |
| 500-first | 10,645 | 0 | 0.00% | 680 | 5000 | 6100 | 6100 |
| 500-repeat | 12,695 | 0 | 0.00% | 420 | 3000 | 4500 | 4500 |

Each virtual user created a chat, started a run, consumed its event stream, checked the saved transcript against a unique expected reply and deleted the chat. Users waited 6–10 seconds between cycles. An HTTP count includes all five operations. The SSE column measures the complete event stream. It does not measure time to first token. Failures can end a cycle early. Concurrent users here means active simulated sessions, not simultaneous model generations.

The first 1,000-user run exhausted the proxy's 1,024 open-file limit. Nginx logged file descriptor errors. The run also recorded timeouts and HTTP 429 responses. Some timeouts raised Locust task exceptions after Locust recorded the failed request. The revised client checks status codes directly. The spike and repeat runs used a 16,384-file limit. Both configurations used 8,192 Nginx worker connections. The first 500-user run overlapped a model warm-up. Use the repeat for capacity planning.

## Hardware and resource use

The shared Linux x86-64 host reported an AMD EPYC 9V74 with a four-core CPU quota, 32 GiB memory limit and Python 3.12.14. Locust 2.48.0, Nginx with TLS, two Uvicorn API processes, two worker processes and PostgreSQL 16 shared the environment. Each worker was configured for up to 200 jobs and the tenant limit was 200. The test service generated two chunks with 50 ms delay per chunk. Traffic stayed on loopback. The identity fixture uses synthetic test users and must stay private.

| Run | Sample span (s) | Mean CPU cores | Peak cgroup GiB | Peak app RSS MiB | Peak DB MiB | Peak DB sessions |
|---|---:|---:|---:|---:|---:|---:|
| 100-ramp | 58 | 1.23 | 4.43 | 372.6 | 9.4 | 5 |
| 100-spike | 58 | 1.04 | 4.50 | 381.4 | 9.7 | 5 |
| 1000-first | 70 | 3.12 | 4.75 | 404.6 | 16.9 | 5 |
| 1000-repeat | 64 | 3.00 | 4.75 | 423.9 | 17.7 | 5 |
| 500-first | 59 | 3.16 | 5.11 | 398.2 | 15.7 | 5 |
| 500-repeat | 59 | 2.97 | 4.62 | 395.4 | 17.0 | 5 |

CPU is the change in the Linux cgroup usage counter divided by elapsed time. Cgroup memory includes cache and other workspace activity. App RSS sums the four processes and can double count shared pages. Database size excludes WAL and the session count includes the monitoring query. Samples were about five seconds apart and may miss short peaks. No commercial model API was billed. Infrastructure prices were unavailable. For a fixed host, multiply its hourly price by elapsed hours and add separately billed storage, network and model usage.

## Real model comparison

| Framework | Trials | Failures | p50 ms | p95 ms | p99 ms |
|---|---:|---:|---:|---:|---:|
| Arvadio | 18 | 0 | 547 | 811 | 811 |
| FastAPI | 18 | 0 | 477 | 755 | 755 |
| Gradio | 18 | 0 | 528 | 688 | 688 |

All three applications used the same CPU-only SmolLM2-135M-Instruct ONNX Q4 weights, tokenizer, two intra-op threads, greedy decoding and a 32-token output cap. Each received the same six fixed questions three times. Request order rotated. One warm-up per framework was excluded. The data contains the prompts and outputs. The benchmark compares completed, stripped text for equality. It does not grade factual accuracy. Some responses stop mid-sentence at the token limit.

Timings include the native HTTP lifecycle over loopback, with one request in flight. Arvadio creates a conversation, submits a run, reads SSE and retrieves the saved result. Gradio submits to a queued interface and waits for completion events. FastAPI streams plain text from one endpoint without history. These APIs provide different services. The comparison cannot isolate framework overhead. With 18 measurements per application, nearest-rank p95 and p99 both select the maximum. Repeat on your hardware before deciding between stacks.

Model quality is a separate concern. This model answered the multiplication question correctly but missed the French translation. Matching text across servers measures delivery, not correctness. A separate two-user exercise ran the model in the PostgreSQL workers and checked six generated replies against the baseline. All six matched. Hosted OpenAI, Claude and Gemini accounts were unavailable, so their latency and rate limits remain unmeasured.

## Reliability and capacity

The largest tested level with zero recorded HTTP failures was **500 simulated users for one minute**. This does not establish a sustainable maximum. The repeat's p95 for a complete event stream was 4.5 seconds. A service with a two-second stream target would already miss it at that level.

With the higher proxy limit, the 1,000-user test saw 399 HTTP 429 responses across 3,067 attempts to start a run. **13.0% of run submissions were rejected**. The other 2,668 runs finished with a matching transcript. The 2.82% aggregate HTTP failure rate includes other operations and understates the impact on a person trying to send a message. Check tenant capacity, backpressure and database wait times before scaling. Raising limits alone can overload downstream services.

In a loopback fault test, a checkpointed LangGraph node encountered a refused connection, HTTP 429 and HTTP 503. Explicit retries on the same thread produced one user turn and one final answer. A separate [PostgreSQL drill](/distributed/) interrupted the primary and promoted a synchronous standby. The first reconnect received 503 and an accepted job recovered in 0.61 seconds in that run. Replaying a node can repeat external actions. Use idempotency keys for business operations.

These are single-host measurements. They do not establish multi-host failover, long-term stability, or a maximum throughput for live model traffic. Use a staging cluster with independent hosts, actual tools and provider quotas before sizing a production rollout.

## Reproduce the measurements

From a checkout of [Arvadio](https://github.com/arvadio/arvadio), run on a disposable Linux host with Docker, OpenSSL, curl, Python 3.12 and ports 18700–18704 available. The load script creates and removes its own database and proxy. Never deploy its synthetic identity fixture.

```bash
python -m venv .bench
source .bench/bin/activate
python -m pip install "arvadio[postgres]==0.11.0"
uv tool install locust==2.48.0
USERS=100 SPAWN_RATE=10 DURATION=60s SAMPLE_SECONDS=5 bash scripts/cluster_soak.sh
```

Run separately with users and spawn rates of 100 and 100 for a spike, 500 and 50 for the medium load, or 1000 and 100 for stress. Each run prints its results directory. A nonzero Locust exit can indicate measured failures. Keep the files for failed runs too. Use the current proxy limits for repeats. For an isolated database recovery drill use `bash scripts/cluster_failover.sh`.

### Compare local inference

Use the same environment. The script verifies both model asset hashes before inference. The comparison starts temporary loopback servers and saves every trial including warm-ups.

```bash
python -m pip install gradio==6.33.1 fastapi==0.168.1 uvicorn==0.58.0 httpx==0.29.0 onnxruntime==1.32.0 numpy==2.5.5 tokenizers==0.22.2
mkdir -p model
base=https://huggingface.co/HuggingFaceTB/SmolLM2-135M-Instruct/resolve/12fd25f77366fa6b3b4b768ec3050bf629380bac
curl -fL "$base/onnx/model_q4.onnx" -o model/model_q4.onnx
curl -fL "$base/tokenizer.json" -o model/tokenizer.json
python scripts/inference_benchmark.py model --output inference.jsonl
```

### Run an endurance test

After the comparison, mix real local inference into approximately one in every 20 requests. The driver checks the returned text against the recorded model output and reports model streams separately under SSE-model. The remaining requests use the synthetic reply. Keep the machine awake and monitor disk space, queue depth, memory and latency over time.

```bash
MODEL_DIR="$PWD/model" INFERENCE_RESULTS="$PWD/inference.jsonl" MODEL_EVERY=20 \
  USERS=32 SPAWN_RATE=2 DURATION=24h SAMPLE_SECONDS=60 bash scripts/cluster_soak.sh
```

To recalculate the short-run tables, extract the [data archive](/benchmarks-0.11.0.zip) and run `python scripts/benchmark_summary.py field-results`. The archive also contains the two-user inference check under `model-smoke/`.

## Check a streaming response locally

Before adding traffic, run this small control with `arvadio run app.py --no-share`. Send **shipping**. The final reply should read **Received shipping** exactly once. The two yields let you check that both fragments reach the transcript. A browser may paint them in one frame.

```python title="app.py"
import arvadio

def control(prompt):
    yield "Received "
    yield prompt

arvadio.serve(control, stream=True)
```

This control checks the response path. Use the linked cluster scripts to reproduce the measurements above.

### Completed 24-hour run on 0.11.0

**The zero-failure check failed.** With 32 simulated users, two API processes and two workers, the driver recorded 1,665,769 HTTP requests and two failures. Both were 502 responses during run admission. The exact cause of the upstream resets is unresolved. There were 333,155 run submissions, 316,571 successful synthetic streams and 16,582 successful local-model streams. The aggregate request p50, p95 and p99 were 9, 260 and 480 ms. Local-model stream completion took 650, 1,900 and 4,000 ms at the same percentiles. These are completion times, not first-token latency. This run predates the development streaming changes. [Inspect the full route and memory table](https://github.com/arvadio/arvadio/blob/main/docs/evidence/endurance-011.md).

### Development streaming measurements

Run `python scripts/native_stream.py` from a checkout with development dependencies, Playwright and Chromium. The fixture withholds the second fragment until Chromium displays the first, and blocks a draft write until the second fragment is visible. A separate `--measure` run removes those gates. This test uses a local LangGraph model fixture and SQLite.

In three ungated trials under concurrent workload, first visible text took 250–488 ms from browser submission. The native graph yielded its first message after 15–16 ms. Two browser runs displayed the complete short answer in one update. The browser measurement includes request admission, network, subscription and rendering. These small samples cannot establish a latency guarantee or production capacity.
