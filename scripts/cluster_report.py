"""Summarize Locust HTTP samples and app RSS. Run after the driver exits."""

import csv
import sys
from datetime import UTC, datetime
from pathlib import Path


def progress(folder):
    """Read percentiles by name. Locust can rewrite the CSV between samples."""
    with (folder / "soak_stats.csv").open(newline="") as stream:
        for row in csv.DictReader(stream):
            if row.get("Name") != "Aggregated":
                continue
            fields = ("Request Count", "Failure Count", "95%", "99%")
            if not all(row.get(field) for field in fields):
                return
            stamp = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
            print(
                f"{stamp} requests={row['Request Count']} failures={row['Failure Count']} "
                f"p95_ms={row['95%']} p99_ms={row['99%']}"
            )
            return


def summarize(folder):
    def rows(name):
        with (folder / name).open(newline="") as stream:
            return list(csv.DictReader(stream))

    samples = rows("memory.csv")
    if len(samples) < 2:
        raise ValueError("At least two memory samples are required")
    duration = int(samples[-1]["epoch"]) - int(samples[0]["epoch"])
    print(f"Observed memory for {duration} seconds across {len(samples)} samples.\n")
    print("| Route | Requests | Failed | Failure rate | p50 ms | p95 ms | p99 ms |")
    print("|---|---:|---:|---:|---:|---:|---:|")
    for row in rows("soak_stats.csv"):
        count = int(row["Request Count"])
        failed = int(row["Failure Count"])
        print(
            f"| {row['Name']} | {count} | {failed} | {failed / max(1, count):.4%} | {row['50%']} | {row['95%']} | {row['99%']} |"
        )
    print("\n| Process | Start MiB | Peak MiB | End MiB |")
    print("|---|---:|---:|---:|")
    for key in list(samples[0])[1:]:
        values = [int(s[key]) / 1024 for s in samples]
        print(
            f"| {key.removesuffix('_kib')} | {values[0]:.2f} | {max(values):.2f} | {values[-1]:.2f} |"
        )


if __name__ == "__main__":
    report = progress if "--progress" in sys.argv else summarize
    report(Path(sys.argv[1]))
