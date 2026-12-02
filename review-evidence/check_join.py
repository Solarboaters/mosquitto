"""Real libmosquitto lifecycle regression; Linux thread termination barrier."""
import ctypes as c
import json, pathlib, socket, subprocess, sys, tempfile, time
lib=c.CDLL(str(pathlib.Path(sys.argv[1]).resolve()))
lib.mosquitto_new.argtypes=[c.c_char_p,c.c_bool,c.c_void_p]
lib.mosquitto_new.restype=c.c_void_p
for name,extra in [('mosquitto_connect',[c.c_char_p,c.c_int,c.c_int]),('mosquitto_loop_start',[]),('mosquitto_disconnect',[]),('mosquitto_loop_stop',[c.c_bool]),('mosquitto_destroy',[])]:
    getattr(lib,name).argtypes=[c.c_void_p]+extra
assert lib.mosquitto_lib_init()==0
with tempfile.TemporaryDirectory(prefix='mosq-join-') as directory:
    with socket.socket() as s:
        s.bind(('127.0.0.1',0)); port=s.getsockname()[1]
    conf=pathlib.Path(directory)/'broker.conf'
    conf.write_text(f'listener {port} 127.0.0.1\nallow_anonymous true\n')
    broker=subprocess.Popen([sys.argv[2],'-c',str(conf)],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    results=[]
    try:
        deadline=time.monotonic()+5
        while True:
            try:
                with socket.create_connection(('127.0.0.1',port),.1):break
            except OSError:
                if time.monotonic()>deadline:raise
                time.sleep(.01)
        for i in range(5):
            client=lib.mosquitto_new(None,True,None)
            assert client
            assert lib.mosquitto_connect(client,b'127.0.0.1',port,60)==0
            existing={p.name for p in pathlib.Path('/proc/self/task').iterdir()}
            assert lib.mosquitto_loop_start(client)==0
            deadline=time.monotonic()+5
            while True:
                created={p.name for p in pathlib.Path('/proc/self/task').iterdir()}-existing
                if created:break
                assert time.monotonic()<deadline,'worker never started'
            assert lib.mosquitto_disconnect(client)==0
            # Wait for the actual worker to exit, not an arbitrary sleep.
            while any((pathlib.Path('/proc/self/task')/tid).exists() for tid in created):
                assert time.monotonic()<deadline,'worker did not exit'
                time.sleep(.001)
            rc=lib.mosquitto_loop_stop(client,False)
            results.append({'iteration':i,'loop_stop':rc,'worker_exited':True})
            lib.mosquitto_destroy(client)
    finally:
        broker.terminate()
        try:broker.wait(3)
        except subprocess.TimeoutExpired:broker.kill();broker.wait()
        lib.mosquitto_lib_cleanup()
print(json.dumps(results,indent=2))
sys.exit(any(r['loop_stop'] for r in results))
