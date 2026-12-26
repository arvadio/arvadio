# Arvadio 0.11.0 endurance run

The 24-hour mixed workload finished with exit code 1 after two failed admissions. This is a historical result for 32 simulated users on one host.

Observed memory for 86355 seconds across 1433 samples.

| Route | Requests | Failed | Failure rate | p50 ms | p95 ms | p99 ms |
|---|---:|---:|---:|---:|---:|---:|
| /api/chats | 333155 | 0 | 0.0000% | 7 | 21 | 61 |
| /api/run | 333155 | 2 | 0.0006% | 11 | 36 | 97 |
| SSE | 316571 | 0 | 0.0000% | 200 | 300 | 480 |
| SSE-model | 16582 | 0 | 0.0000% | 650 | 1900 | 4000 |
| cleanup | 333153 | 0 | 0.0000% | 8 | 24 | 67 |
| history | 333153 | 0 | 0.0000% | 4 | 13 | 33 |
| Aggregated | 1665769 | 2 | 0.0001% | 9 | 260 | 480 |

| Process | Start MiB | Peak MiB | End MiB |
|---|---:|---:|---:|
| api1 | 92.66 | 93.84 | 84.24 |
| api2 | 92.93 | 94.18 | 84.18 |
| worker1 | 556.34 | 584.73 | 563.62 |
| worker2 | 556.16 | 581.91 | 561.81 |
