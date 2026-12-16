"""Recompute the published benchmark tables from the downloadable data."""

import argparse
import csv
import json
import math
from collections import defaultdict
from pathlib import Path


def rows(file):
    with file.open(newline="") as source:
        return list(csv.DictReader(source))


def summarize(folder):
    print(
        "| Run | Requests | Failures | Rate | p50 ms | p95 ms | p99 ms | SSE p95 ms |"
    )
    print("|---|---:|---:|---:|---:|---:|---:|---:|")
    resources = []
    for file in sorted(folder.glob("*/soak_stats.csv")):
        by_name = {r["Name"]: r for r in rows(file)}
        run = file.parent.name
        row = by_name["Aggregated"]
        count = int(row["Request Count"])
        failures = int(row["Failure Count"])
        print(
            f"| {run} | {count:,} | {failures:,} | {failures / count:.2%} | {row['50%']} | {row['95%']} | {row['99%']} | {by_name['SSE']['95%']} |"
        )
        samples = rows(file.with_name("resources.csv"))
        memory = rows(file.with_name("memory.csv"))
        if len(samples) < 2:
            continue
        start, end = samples[0], samples[-1]
        duration = int(end["epoch"]) - int(start["epoch"])
        cores = (
            (int(end["cgroup_cpu_usec"]) - int(start["cgroup_cpu_usec"]))
            / 1e6
            / duration
        )
        db = max(int(s["db_bytes"]) for s in samples if s["db_bytes"]) / 2**20
        rss = (
            max(sum(int(v) for k, v in s.items() if k.endswith("_kib")) for s in memory)
            / 1024
        )
        ram = max(int(s["cgroup_memory_bytes"]) for s in samples) / 2**30
        connections = max(int(s["db_sessions"]) for s in samples if s["db_sessions"])
        resources.append(
            f"| {run} | {duration} | {cores:.2f} | {ram:.2f} | {rss:.1f} | {db:.1f} | {connections} |"
        )
    print(
        "\n| Run | Sample span (s) | Mean CPU cores | Peak cgroup GiB | Peak app RSS MiB | Peak DB MiB | Peak DB sessions |"
    )
    print("|---|---:|---:|---:|---:|---:|---:|")
    print(*resources, sep="\n")
    path = folder / "inference.jsonl"
    if not path.exists():
        return
    timings = defaultdict(list)
    failures = defaultdict(int)
    for line in path.read_text().splitlines():
        item = json.loads(line)
        if item["trial"] == 0:
            continue
        timings[item["method"]].append(item["ms"])
        failures[item["method"]] += int("error" in item)
    print("\n| Framework | Trials | Failures | p50 ms | p95 ms | p99 ms |")
    print("|---|---:|---:|---:|---:|---:|")
    for name, times in sorted(timings.items()):
        percentiles = [
            sorted(times)[math.ceil(p * len(times)) - 1] for p in (0.5, 0.95, 0.99)
        ]
        print(
            f"| {name} | {len(times)} | {failures[name]} | "
            + " | ".join(f"{v:.0f}" for v in percentiles)
            + " |"
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    summarize(parser.parse_args().folder)
