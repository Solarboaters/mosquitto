# Independent Linux lifecycle regression for #3842

Run `python3 review-evidence/check_join.py /absolute/path/libmosquitto.so /absolute/path/mosquitto`.
The script starts and stops a private loopback-only broker, uses real libmosquitto,
and waits for the actual Linux worker thread to exit before calling loop_stop.
It does not use an arbitrary delay to trigger the race or modify any installed service.

On 2b52e4c2: five cycles returned 0 from loop_stop. Replacing only lib/thread_mosq.c
with its parent version, rebuilding, and rerunning: five cycles returned 3 (INVAL).
The original file was restored and the library rebuilt afterward.
This demonstrates failed join eligibility, not a measured stack-memory leak or Windows validation.

This branch is review evidence for the existing PR, not a competing implementation.
