# Independent shutdown regression for #3828

On Linux, build the injection hook:

```
cc -shared -fPIC review-evidence/signal-before-wait.c -ldl -o review-evidence/signal-before-wait.so
python3 review-evidence/check_signal.py /absolute/path/to/mosquitto
```

The test starts five private loopback-only brokers. A hook raises SIGTERM in the
reported race window immediately before the real epoll/poll wait. It verifies
the hook ran and requires clean termination within two seconds; on timeout it
kills only its own disposable broker child. No installed service is touched.

Linux epoll results: parent d2b609b4 timed out 5/5; dc9465ec exited with status 0
in all 5 runs, approximately 0.003 seconds each. Three existing bridge regression
tests also passed. Tested with WebSockets/HTTP disabled. This does not establish
kqueue or Windows behavior; the poll hook is provided but was not exercised.

This is evidence for the existing PR, not a competing implementation.
