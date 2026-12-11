# SPDX-FileCopyrightText: 2015-present William Schoenell <wschoenell@gmail.com>
# SPDX-License-Identifier: GPL-2.0-or-later
"""SONOFF against a fake Tasmota device; no hardware needed."""

import json
import random
import socket
import threading
import time
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest
from chimera.core.bus import Bus
from chimera.core.exceptions import ChimeraException
from chimera.core.manager import Manager
from chimera.core.site import Site

from chimera_sonoff.instruments.sonoff import SONOFF

USER = "admin"
PASSWORD = "p&ss word=1"  # characters that break an unencoded query string


class FakeTasmota:
    """Answers /cm the way Tasmota does, for a device with `relays` relays."""

    def __init__(self, relays):
        self.relays = dict.fromkeys(range(1, relays + 1), False)
        fake = self

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                url = urllib.parse.urlparse(self.path)
                query = urllib.parse.parse_qs(url.query)
                self.send_response(200)
                self.end_headers()
                self.wfile.write(json.dumps(fake.reply(url.path, query)).encode())

            def log_message(self, *args):
                pass

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.address = f"127.0.0.1:{self.server.server_port}"
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def reply(self, path, query):
        if query.get("user") != [USER] or query.get("password") != [PASSWORD]:
            return {"WARNING": "Need user=<username>&password=<password>"}
        name, *arg = query["cmnd"][0].split()
        relay = int(name.removeprefix("POWER") or 1)
        if arg:
            self.relays[relay] = arg[0] in ("ON", "1")
        key = "POWER" if len(self.relays) == 1 else f"POWER{relay}"
        return {key: "ON" if self.relays[relay] else "OFF"}

    def close(self):
        self.server.shutdown()
        self.server.server_close()


@pytest.fixture
def tasmota():
    fake = FakeTasmota(relays=2)
    yield fake
    fake.close()


@pytest.fixture
def manager():
    bus = Bus(f"tcp://127.0.0.1:{random.randint(20000, 60000)}")
    bus_thread = threading.Thread(target=bus.run_forever, daemon=True)
    bus_thread.start()
    assert bus._bus_started.wait(5)
    manager = Manager(bus, site=Site())
    yield manager
    manager.shutdown()
    bus.shutdown()
    bus_thread.join(timeout=10)


@pytest.fixture
def sonoff(manager, tasmota):
    config = {
        "device": tasmota.address,
        "output": 2,
        "user": USER,
        "password": PASSWORD,
    }
    return manager.add_class(SONOFF, "sonoff", config)


def wait_for(predicate, timeout=5.0):
    deadline = time.monotonic() + timeout
    while not predicate() and time.monotonic() < deadline:
        time.sleep(0.05)
    return predicate()


def standalone(address, **config):
    switch = SONOFF()
    switch["device"] = address
    switch["user"] = USER
    switch["password"] = PASSWORD
    for key, value in config.items():
        switch[key] = value
    return switch


def test_switch_on_and_off(sonoff, tasmota):
    events = []
    sonoff.switched_on += lambda: events.append("on")
    sonoff.switched_off += lambda: events.append("off")

    assert sonoff.switch_on() is True
    assert tasmota.relays == {1: False, 2: True}
    assert sonoff.is_switched_on() is True
    assert wait_for(lambda: events == ["on"])

    # already on: nothing to switch, no second event
    assert sonoff.switch_on() is True

    assert sonoff.switch_off() is True
    assert tasmota.relays == {1: False, 2: False}
    assert wait_for(lambda: events == ["on", "off"])


def test_reads_state_changed_on_the_device(sonoff, tasmota):
    tasmota.relays[2] = True
    assert sonoff.is_switched_on() is True
    tasmota.relays[2] = False
    assert sonoff.is_switched_on() is False


def test_single_relay_device():
    fake = FakeTasmota(relays=1)
    try:
        fake.relays[1] = True
        assert standalone(fake.address).is_switched_on() is True
    finally:
        fake.close()


def test_rejected_credentials_raise_without_leaking_them(tasmota):
    switch = standalone(tasmota.address, password="wrong")
    with pytest.raises(ChimeraException, match="unexpected reply") as error:
        switch.is_switched_on()
    assert "wrong" not in str(error.value)


def test_silent_device_times_out():
    # accepts the connection and never answers
    silent = socket.socket()
    silent.bind(("127.0.0.1", 0))
    silent.listen(1)
    try:
        address = f"127.0.0.1:{silent.getsockname()[1]}"
        switch = standalone(address, switch_timeout=0.3)
        t0 = time.monotonic()
        with pytest.raises(OSError):
            switch.is_switched_on()
        assert time.monotonic() - t0 < 3
    finally:
        silent.close()
