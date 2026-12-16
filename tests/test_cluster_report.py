from scripts.cluster_report import progress


def test_live_percentiles_follow_headers(tmp_path, capsys):
    stats = tmp_path / "soak_stats.csv"
    stats.write_text(
        "Name,Request Count,Failure Count,90%,95%,98%,99%\n"
        "SSE,790,0,280,330,440,510\n"
        "Aggregated,3950,0,210,260,290,330\n"
    )
    progress(tmp_path)
    assert capsys.readouterr().out.endswith(
        "requests=3950 failures=0 p95_ms=260 p99_ms=330\n"
    )
    stats.write_text("Name,Request Count,Failure Count,95%,99%\nAggregated,4")
    progress(tmp_path)
    assert capsys.readouterr().out == ""
