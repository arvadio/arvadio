"""Optional OpenTelemetry integration. The host owns exporters and shutdown."""

import json
import logging
import time

logger = logging.getLogger("arvadio.runs")


def observer(*, meter=None, tracer=None):
    """Create a Production.observe hook without collecting user or thread identifiers."""
    from opentelemetry import metrics, trace

    meter = meter or metrics.get_meter("arvadio")
    tracer = tracer or trace.get_tracer("arvadio")
    runs = meter.create_counter("arvadio.run.outcomes")
    duration = meter.create_histogram("arvadio.run.duration", unit="s")
    counts = {
        k: meter.create_counter(f"arvadio.run.{k}")
        for k in ("tools", "models", "reported", "input_tokens", "output_tokens")
    }

    def observe(event):
        status = event["status"]
        seconds = max(0.0, float(event["seconds"]))
        labels = {"arvadio.status": status}
        usage = {k: int(event["usage"].get(k, 0)) for k in counts}
        end = time.time_ns()
        span = tracer.start_span(
            "arvadio.run", attributes=labels, start_time=end - int(seconds * 1e9)
        )
        try:
            if status in ("failed", "timed_out"):
                span.set_status(trace.StatusCode.ERROR)
            runs.add(1, labels)
            duration.record(seconds, labels)
            for key, counter in counts.items():
                counter.add(usage[key], labels)
            logger.info(
                json.dumps(
                    {
                        "event": "run.outcome",
                        "status": status,
                        "seconds": seconds,
                        **usage,
                    }
                )
            )
        finally:
            span.end(end_time=end)

    return observe
