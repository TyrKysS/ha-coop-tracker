"""Home Assistant Core and Supervisor access."""

import os
from typing import Any

import aiohttp

CORE = os.environ.get("HA_URL", "http://supervisor/core")
SUPERVISOR = os.environ.get("SUPERVISOR_URL", "http://supervisor")
TOKEN = os.environ.get("SUPERVISOR_TOKEN", "")
TIMEOUT = aiohttp.ClientTimeout(total=20)


def client() -> aiohttp.ClientSession:
    return aiohttp.ClientSession(
        headers={"Authorization": f"Bearer {TOKEN}"}, timeout=TIMEOUT
    )


async def cameras(http: aiohttp.ClientSession) -> list[dict[str, str]]:
    async with http.get(f"{CORE}/api/states") as r:
        r.raise_for_status()
        states = await r.json()
    return [
        {
            "id": s["entity_id"],
            "name": s["attributes"].get("friendly_name", s["entity_id"]),
        }
        for s in states
        if s["entity_id"].startswith("camera.")
    ]


async def snapshot(http: aiohttp.ClientSession, entity_id: str) -> bytes:
    async with http.get(f"{CORE}/api/camera_proxy/{entity_id}") as r:
        r.raise_for_status()
        return await r.read()


async def mqtt_service(http: aiohttp.ClientSession) -> dict[str, Any] | None:
    """Broker offered by the Mosquitto app, or None when there is not one."""
    async with http.get(f"{SUPERVISOR}/services/mqtt") as r:
        if r.status != 200:
            return None
        return (await r.json()).get("data") or None
