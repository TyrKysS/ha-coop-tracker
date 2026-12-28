"""Home Assistant Core access."""

import os
from collections.abc import Callable
from typing import Any

import aiohttp

CORE = os.environ.get("HA_URL", "http://supervisor/core")
TOKEN = os.environ.get("SUPERVISOR_TOKEN", "")
TIMEOUT = aiohttp.ClientTimeout(total=20)


class HelperError(Exception):
    """The dropdown helper cannot be created or used."""

    def __init__(self, code: str, text: str) -> None:
        super().__init__(text)
        self.code = code  # lets the web UI show a translated message


def client() -> aiohttp.ClientSession:
    return aiohttp.ClientSession(
        headers={"Authorization": f"Bearer {TOKEN}"}, timeout=TIMEOUT
    )


async def _states(http: aiohttp.ClientSession, domain: str) -> list[dict[str, Any]]:
    async with http.get(f"{CORE}/api/states") as r:
        r.raise_for_status()
        return [s for s in await r.json() if s["entity_id"].startswith(f"{domain}.")]


def _choices(states: list[dict[str, Any]]) -> list[dict[str, str]]:
    return [
        {
            "id": s["entity_id"],
            "name": s["attributes"].get("friendly_name", s["entity_id"]),
        }
        for s in states
    ]


async def cameras(http: aiohttp.ClientSession) -> list[dict[str, str]]:
    return _choices(await _states(http, "camera"))


async def helpers(
    http: aiohttp.ClientSession, suitable: Callable[[list[str]], bool]
) -> list[dict[str, str]]:
    """Dropdown helpers whose options are suitable."""
    return _choices(
        [
            s
            for s in await _states(http, "input_select")
            if suitable(s["attributes"].get("options", []))
        ]
    )


async def create_helper(
    http: aiohttp.ClientSession, name: str, options: list[str]
) -> str:
    """Creates a dropdown helper, the same way as the Home Assistant UI does."""
    before = {s["entity_id"] for s in await _states(http, "input_select")}
    async with http.ws_connect(f"{CORE}/api/websocket") as ws:
        await ws.receive_json(timeout=10)  # auth_required
        await ws.send_json({"type": "auth", "access_token": TOKEN})
        if (await ws.receive_json(timeout=10))["type"] != "auth_ok":
            raise HelperError("login", "Home Assistant refused the login")
        await ws.send_json(
            {
                "id": 1,
                "type": "input_select/create",
                "name": name,
                "icon": "mdi:bird",
                "options": options,
            }
        )
        reply = await ws.receive_json(timeout=10)
        if not reply.get("success"):
            raise HelperError(
                "create", reply.get("error", {}).get("message", "unknown error")
            )
    created = [
        s["entity_id"]
        for s in await _states(http, "input_select")
        if s["entity_id"] not in before and s["attributes"].get("options") == options
    ]
    if not created:
        raise HelperError("create", "the helper was not created")
    return created[0]


async def helper_options(http: aiohttp.ClientSession, entity_id: str) -> list[str]:
    async with http.get(f"{CORE}/api/states/{entity_id}") as r:
        if r.status == 404:
            raise HelperError("missing", f"{entity_id} does not exist")
        r.raise_for_status()
        return (await r.json())["attributes"].get("options", [])


async def select_option(
    http: aiohttp.ClientSession, entity_id: str, option: str
) -> None:
    async with http.post(
        f"{CORE}/api/services/input_select/select_option",
        json={"entity_id": entity_id, "option": option},
    ) as r:
        r.raise_for_status()


async def snapshot(http: aiohttp.ClientSession, entity_id: str) -> bytes:
    async with http.get(f"{CORE}/api/camera_proxy/{entity_id}") as r:
        r.raise_for_status()
        return await r.read()
