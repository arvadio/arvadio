#!/usr/bin/env bash
# Linux + Docker. Only synthetic users, loopback listeners and disposable data.
set -euo pipefail
cd "$(dirname "$0")/.."
command -v locust >/dev/null
command -v uvicorn >/dev/null
lab=$(mktemp -d)
echo "Report directory $lab"
pids=()
containers=()
cleanup() {
    if [[ -n "${driver:-}" ]]; then kill "$driver" 2>/dev/null || true; fi
    for pid in "${pids[@]}"; do kill "$pid" 2>/dev/null || true; done
    for id in "${containers[@]}"; do docker rm -fv "$id" >/dev/null || true; done
    rm -f "$lab/key.pem"
}
trap cleanup EXIT
trap 'exit 130' INT TERM
db=$(docker run -d -p 127.0.0.1::5432 -e POSTGRES_PASSWORD=fixture-only postgres:16-alpine)
containers+=("$db")
port=$(docker port "$db" 5432/tcp | cut -d: -f2)
export ARVADIO_TEST_POSTGRES="postgresql://postgres:fixture-only@127.0.0.1:$port/postgres"
for i in {1..60}; do
    if docker exec "$db" pg_isready -h 127.0.0.1 -U postgres >/dev/null; then break; fi
    sleep 1
done
openssl req -x509 -nodes -newkey rsa:2048 -days 7 -subj /CN=localhost -addext 'subjectAltName=IP:127.0.0.1' -keyout "$lab/key.pem" -out "$lab/cert.pem" 2>/dev/null
export ARVADIO_TEST_CA="$lab/cert.pem"
for i in 1 2 3 4; do
    role=api
    if [ "$i" -gt 2 ]; then role=worker; fi
    PYTHONPATH="$PWD${PYTHONPATH:+:$PYTHONPATH}" ARVADIO_ROLE=$role uvicorn fixture:create --factory --app-dir tests/cluster --port 1870$i --host 127.0.0.1 --no-access-log >"$lab/$i.log" 2>&1 &
    pids+=("$!")
done
for i in 1 2 3 4; do
    curl -fs --retry 30 --retry-delay 1 --retry-connrefused "http://127.0.0.1:1870$i/ready" >/dev/null
    role=api
    if [ "$i" -gt 2 ]; then role=worker; fi
    echo "Ready: $role on 1870$i"
    kill -0 "${pids[i-1]}"
done
proxy=$(docker run -d --ulimit nofile=16384:16384 --network host -v "$lab:/lab:ro" -v "$PWD/tests/cluster/nginx.conf:/etc/nginx/nginx.conf:ro" nginx:alpine)
containers+=("$proxy")
curl -fs --retry 10 --retry-connrefused --cacert "$ARVADIO_TEST_CA" https://127.0.0.1:18700/ready >/dev/null
echo "Nginx ready. Starting ${USERS:-32} users for ${DURATION:-2h}."
locust -f tests/cluster/locustfile.py --headless -u "${USERS:-32}" -r "${SPAWN_RATE:-1}" -t "${DURATION:-2h}" --stop-timeout 40 -H https://127.0.0.1:18700 --csv "$lab/soak" --only-summary > "$lab/soak.log" 2>&1 &
driver=$!
echo 'epoch,cgroup_cpu_usec,cgroup_memory_bytes,db_bytes,db_sessions' >"$lab/resources.csv"
echo 'epoch,api1_kib,api2_kib,worker1_kib,worker2_kib' >"$lab/memory.csv"
while kill -0 "$driver" 2>/dev/null; do
    printf '%s' "$(date +%s)" >>"$lab/memory.csv"
    for pid in "${pids[@]}"; do
        printf ',%s' "$(ps -p "$pid" -o rss= | tr -d ' ')" >>"$lab/memory.csv"
    done
    echo >>"$lab/memory.csv"
    if [[ -s "$lab/soak_stats.csv" ]]; then
        python scripts/cluster_report.py "$lab" --progress
    fi
    if [[ -r /sys/fs/cgroup/cpu.stat && -r /sys/fs/cgroup/memory.current ]]; then
        db_sample=$(docker exec "$db" psql -U postgres -At -F, -c "SELECT pg_database_size(current_database()), count(*) FROM pg_stat_activity WHERE datname=current_database()" || echo ',')
        echo "$(date +%s),$(awk '/^usage_usec /{print $2}' /sys/fs/cgroup/cpu.stat),$(cat /sys/fs/cgroup/memory.current),$db_sample" >>"$lab/resources.csv"
    fi
    sleep "${SAMPLE_SECONDS:-15}"
done
result=0
wait "$driver" || result=$?
unset driver
tail -1 "$lab/soak_stats.csv"
python scripts/cluster_report.py "$lab" | tee "$lab/report.md"
exit "$result"
