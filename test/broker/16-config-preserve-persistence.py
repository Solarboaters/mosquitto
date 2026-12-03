#!/usr/bin/env python3

# Startup errors must not replace an existing snapshot with an empty database.

from mosq_test_helper import *
import tempfile

mosq_test.require_features(["WITH_PERSISTENCE", "WITH_TLS"])
port = mosq_test.get_port()
failures = []

with tempfile.TemporaryDirectory(prefix="persist-startup-", dir=".") as directory:
    directory = Path(directory).resolve()
    config = directory / "broker.conf"
    snapshot = directory / "mosquitto.db"
    settings = (
        f"listener {port} 127.0.0.1\n"
        "allow_anonymous true\n"
        "persistence true\n"
        f"persistence_location {directory}{os.sep}\n"
    )
    config.write_text(settings)
    connect = mqtt_packets.gen_connect("startup-persistence")
    connack = mqtt_packets.gen_connack(rc=0)
    publish = mqtt_packets.gen_publish("test/preserved", qos=1, mid=1,
                                       payload="keep me", retain=True)
    with MosquittoBroker(port=port, config_file_name=str(config),
                         config=settings, add_port_to_config=False,
                         remove_files=False):
        with mosq_test.do_client_connect(connect, connack, port=port) as sock:
            mosq_test.do_send_receive(sock, publish,
                                     mqtt_packets.gen_puback(1), "puback")
    original = snapshot.read_bytes()

    for label, extra, args, data, expected_rc in [
        ("invalid configuration",
         "enable_proxy_protocol 2\ncertfile unused.crt\nkeyfile unused.key\n",
         [], original, 3),
        ("configuration check", "", ["--test-config"], original, 0),
        ("failed database restore", "", [], original[:16], 1),
    ]:
        config.write_text(settings + extra)
        snapshot.write_bytes(data)
        result = subprocess.run([str(mosq_paths.mosquitto), "-c", str(config), *args],
                                capture_output=True, timeout=10)
        assert result.returncode == expected_rc, result.stderr.decode()
        if snapshot.read_bytes() != data:
            failures.append(label)
            print(f"FAIL {label}: snapshot changed from {len(data)} to "
                  f"{snapshot.stat().st_size} bytes")
        else:
            print(f"PASS {label}: snapshot unchanged")

    # Normal shutdown must still save data and normal restart must restore it.
    config.write_text(settings)
    snapshot.write_bytes(original)
    with MosquittoBroker(port=port, config_file_name=str(config),
                         config=settings, add_port_to_config=False,
                         remove_files=False):
        with mosq_test.do_client_connect(connect, connack, port=port) as sock:
            mosq_test.do_send_receive(sock, mqtt_packets.gen_subscribe(1, "test/preserved", 0),
                                     mqtt_packets.gen_suback(1, 0), "suback")
            expected = mqtt_packets.gen_publish("test/preserved", qos=0,
                                               payload="keep me", retain=True)
            mosq_test.expect_packet(sock, "retained after restart", expected)
    print("PASS normal shutdown and restart: retained payload restored")

assert not failures, failures
