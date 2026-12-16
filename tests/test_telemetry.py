import json
import logging

from opentelemetry.sdk.metrics import MeterProvider
from opentelemetry.sdk.metrics.export import InMemoryMetricReader
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import SimpleSpanProcessor
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter
from opentelemetry.trace import StatusCode

from arvadio.telemetry import observer


def test_private_telemetry(caplog):
    reader = InMemoryMetricReader()
    provider = MeterProvider(metric_readers=[reader])
    traces = TracerProvider()
    exporter = InMemorySpanExporter()
    traces.add_span_processor(SimpleSpanProcessor(exporter))
    record = observer(
        meter=provider.get_meter("test"), tracer=traces.get_tracer("test")
    )
    with caplog.at_level(logging.INFO, logger="arvadio.runs"):
        record(
            {
                "owner": "private123",
                "thread": "private123",
                "status": "timed_out",
                "seconds": 1.5,
                "usage": {"input_tokens": 12, "prompt": "private123"},
            }
        )
    data = reader.get_metrics_data()
    metrics = {
        m.name: m.data.data_points[0]
        for m in data.resource_metrics[0].scope_metrics[0].metrics
    }
    assert metrics["arvadio.run.input_tokens"].value == 12
    assert metrics["arvadio.run.duration"].sum == 1.5
    (span,) = exporter.get_finished_spans()
    assert span.status.status_code == StatusCode.ERROR
    assert span.end_time - span.start_time == 1500000000
    assert json.loads(caplog.records[-1].message)["input_tokens"] == 12
    assert "private123" not in data.to_json() + span.to_json() + caplog.text
    provider.shutdown()
    traces.shutdown()
