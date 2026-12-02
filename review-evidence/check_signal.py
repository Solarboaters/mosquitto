"""Inject the reported signal timing into a real disposable broker, Linux only."""
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import time

here = Path(__file__).resolve().parent
broker = Path(sys.argv[1]).resolve()
results = []
for attempt in range(5):
    with tempfile.TemporaryDirectory(prefix='mosq-signal-') as directory:
        with socket.socket() as reserve:
            reserve.bind(('127.0.0.1', 0))
            port = reserve.getsockname()[1]
        conf = Path(directory) / 'broker.conf'
        conf.write_text(f'listener {port} 127.0.0.1\nallow_anonymous true\n')
        start = time.monotonic()
        p = subprocess.Popen([str(broker), '-c', str(conf)], env=dict(os.environ, LD_PRELOAD=str(here / 'signal-before-wait.so')), stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        try:
            out, _ = p.communicate(timeout=2)
            timed_out = False
        except subprocess.TimeoutExpired:
            p.kill()
            out, _ = p.communicate()
            timed_out = True
        assert b'TEST: SIGTERM' in out, out.decode()
        result = dict(attempt=attempt, timed_out=timed_out, returncode=p.returncode, seconds=round(time.monotonic()-start, 3), output=out.decode())
        results.append(result)
print(json.dumps(results, indent=2))
sys.exit(any(x['timed_out'] or x['returncode'] for x in results))
