# SPDX-FileCopyrightText: 2015-present William Schoenell <wschoenell@gmail.com>
# SPDX-License-Identifier: GPL-2.0-or-later
"""Sonoff and other Tasmota relays, switched through Tasmota's HTTP command API."""

import json
import urllib.parse
import urllib.request

from chimera.core.chimeraobject import ChimeraObject
from chimera.core.exceptions import ChimeraException
from chimera.core.lock import lock
from chimera.interfaces.switch import Switch

DEFAULT_TIMEOUT = 5.0


class SONOFF(ChimeraObject, Switch):
    __config__ = {
        "device": "192.168.0.254",  # host or host:port of the Tasmota device
        "output": 1,  # relay number, for devices with more than one
        "switch_timeout": DEFAULT_TIMEOUT,  # seconds to wait for the device
        "user": "",
        "password": "",
    }

    @lock
    def switch_on(self):
        return self._switch(True)

    @lock
    def switch_off(self):
        return self._switch(False)

    def is_switched_on(self):
        return self._command(f"POWER{self['output']}")

    def _switch(self, on):
        if self.is_switched_on() == on:
            return True
        if self._command(f"POWER{self['output']} {'ON' if on else 'OFF'}") != on:
            return False
        if on:
            self.switched_on()
        else:
            self.switched_off()
        return True

    def _command(self, cmnd):
        query = urllib.parse.urlencode(
            {"user": self["user"], "password": self["password"], "cmnd": cmnd}
        )
        # a silent device must not block the caller forever
        timeout = self["switch_timeout"] or DEFAULT_TIMEOUT
        with urllib.request.urlopen(
            f"http://{self['device']}/cm?{query}", timeout=timeout
        ) as response:
            reply = json.loads(response.read().decode())
        return self._is_on(reply)

    def _is_on(self, reply):
        # single-relay devices answer POWER even when asked for POWER1
        for key in (f"POWER{self['output']}", "POWER"):
            if key in reply:
                return reply[key] == "ON"
        raise ChimeraException(f"{self['device']}: unexpected reply {reply}")
