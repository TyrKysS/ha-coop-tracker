"""Publishes the result as a Home Assistant device through MQTT discovery."""

import asyncio
import json
import logging
import ssl
from typing import Any

import aiohttp
import aiomqtt

from . import homeassistant

log = logging.getLogger(__name__)

BASE = "coop_tracker"
DISCOVERY = f"homeassistant/device/{BASE}/config"
STATE = f"{BASE}/state"
AVAILABILITY = f"{BASE}/availability"
RETRY = 15


def discovery() -> dict[str, Any]:
    def sensor(key: str, name: str, icon: str, **extra: Any) -> dict[str, Any]:
        return {
            "platform": "sensor",
            "unique_id": f"{BASE}_{key}",
            "default_entity_id": f"sensor.{BASE}_{key}",
            "name": name,
            "icon": icon,
            "value_template": f"{{{{ value_json.{key} }}}}",
            **extra,
        }

    count = {"state_class": "measurement"}
    return {
        "device": {"identifiers": [BASE], "name": "Coop Tracker"},
        "origin": {"name": "Coop Tracker"},
        "state_topic": STATE,
        "availability_topic": AVAILABILITY,
        "components": {
            "roost": sensor(
                "roost",
                "Roost",
                "mdi:bird",
                device_class="enum",
                options=["all", "some", "none"],
            ),
            "hens_in_zone": sensor("hens_in_zone", "Hens in zone", "mdi:counter", **count),
            "hens_visible": sensor("hens_visible", "Hens visible", "mdi:eye", **count),
        },
    }


class Publisher:
    def __init__(self, options: dict[str, Any], http: aiohttp.ClientSession) -> None:
        self._options = options
        self._http = http
        self._payload: dict[str, Any] | None = None  # None = result unavailable
        self._changed = asyncio.Event()
        self.connected = False

    def publish(self, payload: dict[str, Any] | None) -> None:
        self._payload = payload
        self._changed.set()

    async def _broker(self) -> dict[str, Any] | None:
        if host := self._options.get("mqtt_host"):
            return {
                "host": host,
                "port": self._options.get("mqtt_port", 1883),
                "username": self._options.get("mqtt_username"),
                "password": self._options.get("mqtt_password"),
            }
        return await homeassistant.mqtt_service(self._http)

    async def run(self) -> None:
        while True:
            try:
                broker = await self._broker()
                if broker is None:
                    log.warning("No MQTT broker found, retrying in %s s", RETRY)
                else:
                    await self._session(broker)
            except (aiomqtt.MqttError, aiohttp.ClientError, TimeoutError) as e:
                log.warning("MQTT: %s, retrying in %s s", e, RETRY)
            finally:
                self.connected = False
            await asyncio.sleep(RETRY)

    async def _session(self, broker: dict[str, Any]) -> None:
        async with aiomqtt.Client(
            broker["host"],
            int(broker["port"]),
            username=broker.get("username") or None,
            password=broker.get("password") or None,
            tls_context=ssl.create_default_context() if broker.get("ssl") else None,
            will=aiomqtt.Will(AVAILABILITY, "offline", qos=1, retain=True),
        ) as mqtt:
            await mqtt.publish(DISCOVERY, json.dumps(discovery()), qos=1, retain=True)
            self.connected = True
            log.info("Connected to MQTT broker %s", broker["host"])
            while True:
                self._changed.clear()
                if self._payload is None:
                    await mqtt.publish(AVAILABILITY, "offline", qos=1, retain=True)
                else:
                    await mqtt.publish(STATE, json.dumps(self._payload), qos=1, retain=True)
                    await mqtt.publish(AVAILABILITY, "online", qos=1, retain=True)
                # Republishing every minute also reveals a dead connection.
                try:
                    await asyncio.wait_for(self._changed.wait(), 60)
                except TimeoutError:
                    pass
