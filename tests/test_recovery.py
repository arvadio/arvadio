import os
import subprocess
import sys
from pathlib import Path


def test_process_restart(tmp_path):
    source = Path.cwd()
    env = dict(os.environ, PYTHONPATH=str(source))
    prefix = """
from examples.recovery import build
from arvadio.engine import Manager
from pathlib import Path
import os,time
m=Manager(build(),'.arvadio/index.db')
"""
    crash = (
        prefix
        + """
t=m.store.create('alice')
Path('id').write_text(t)
m.submit('alice',t,'',prompt='draft')
for _ in range(100):
    if m.state(t).next==('finish',): os._exit(42)
    time.sleep(.02)
"""
    )
    restart = (
        prefix
        + """
t=Path('id').read_text()
row,w,p=m.view('alice',t)
assert p and not w and row['status']=='paused'
m.submit('alice',t,row['execution']).join()
row,w,p=m.view('alice',t)
assert row['status']=='completed' and not p
assert row['history']==[['user','draft'],['assistant','Draft saved.'],['assistant','Completed the saved draft.']]
"""
    )
    assert (
        subprocess.run(
            [sys.executable, "-c", crash],
            check=False,
            env=env,
            cwd=tmp_path,
            timeout=15,
        ).returncode
        == 42
    )
    subprocess.run(
        [sys.executable, "-c", restart], env=env, cwd=tmp_path, timeout=15, check=True
    )
