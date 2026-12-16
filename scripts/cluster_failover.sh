#!/usr/bin/env bash
# Only the disposable primary created by this script is killed.
cd "$(dirname "$0")/.." || exit 1
set -eu
net=arv-repl-$$
docker network create "$net"
ids=()
cleanup(){
 for id in "${ids[@]}"; do docker rm -fv "$id"; done
 docker network rm "$net"
}
trap cleanup EXIT
primary=$(docker run -d --network "$net" --network-alias primary -p 127.0.0.1::5432 -e POSTGRES_PASSWORD=fixture-only postgres:16-alpine)
ids+=("$primary")
for i in {1..60}; do
 if docker exec "$primary" pg_isready -h 127.0.0.1 -U postgres >/dev/null; then break; fi
 sleep 1
done
subnet=$(docker network inspect "$net" -f '{{(index .IPAM.Config 0).Subnet}}')
docker exec "$primary" sh -c "echo 'host replication postgres $subnet scram-sha-256' >> \"\$PGDATA/pg_hba.conf\""
docker exec "$primary" psql -U postgres -c 'SELECT pg_reload_conf()'
standby=$(docker run -d --network "$net" -p 127.0.0.1::5432 -e PGPASSWORD=fixture-only --user postgres postgres:16-alpine sh -ec 'chmod 700 "$PGDATA"; pg_basebackup -h primary -U postgres -D "$PGDATA" -R -X stream; exec postgres')
ids+=("$standby")
for i in {1..60}; do
 if docker exec "$standby" pg_isready -h 127.0.0.1 -U postgres >/dev/null; then break; fi
 sleep 1
done
docker exec "$primary" psql -U postgres -c "ALTER SYSTEM SET synchronous_standby_names='*'"
docker exec "$primary" psql -U postgres -c 'SELECT pg_reload_conf()'
sleep 1
test "$(docker exec "$primary" psql -U postgres -Atc "SELECT count(*) FROM pg_stat_replication WHERE state='streaming' AND sync_state='sync'")" = 1
docker exec "$primary" psql -U postgres -c "SELECT state,sync_state FROM pg_stat_replication"
port(){ docker port "$1" 5432/tcp | cut -d: -f2; }
export ARVADIO_TEST_POSTGRES="postgresql://postgres:fixture-only@127.0.0.1:$(port "$primary"),127.0.0.1:$(port "$standby")/postgres?target_session_attrs=read-write"
export PRIMARY="$primary" STANDBY="$standby"
PYTHONPATH=tests python - <<'PY'
import os,subprocess,time
from test_cluster import browser,submit,state,wait_until
with browser('drill') as client:
    tid=client.post('/api/chats').json()['id']
    first=submit(client,tid,prompt='report').json()
    assert first.get('execution'), first
    start=time.monotonic()
    subprocess.run(['docker','kill',os.environ['PRIMARY']],check=True)
    subprocess.run(['docker','exec','-u','postgres',os.environ['STANDBY'],'pg_ctl','promote'],check=True)
    print('first reconnect',client.get('/api/chat?id='+tid).status_code)
    assert submit(client,tid,prompt='report').json()==first
    with browser('drill','worker'):
        wait_until(lambda:state(client,tid)['status']=='completed')
        assert state(client,tid)['history']==[['user','report'],['assistant','start report']]
        print('Recovered accepted job',round(time.monotonic()-start,2),'seconds')
PY
