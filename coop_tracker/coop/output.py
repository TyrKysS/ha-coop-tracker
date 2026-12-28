"""Writes the result to a dropdown helper (input_select) in Home Assistant."""

import asyncio
import logging

import aiohttp

from . import homeassistant
from .logic import ALL, NONE, SOME

log = logging.getLogger(__name__)

UNKNOWN = "Neznámý"
OPTIONS = {ALL: "Všechny na bidle", SOME: "Část na bidle", NONE: "Žádná na bidle"}
ALL_OPTIONS = [*OPTIONS.values(), UNKNOWN]
HELPER_NAME = "Slepice na bidle"
# Repeated writes correct manual changes and keep `last_reported` fresh, which lets
# automations notice that the app has stopped.
REPEAT = 60
RETRY = 10


class HelperOutput:
    def __init__(self, http: aiohttp.ClientSession) -> None:
        self._http = http
        self._helper = ""
        self._option = UNKNOWN
        self._abandoned: set[str] = set()
        self._changed = asyncio.Event()
        self.error: str | None = None

    def use(self, helper: str) -> None:
        if helper != self._helper:
            if self._helper:
                self._abandoned.add(self._helper)  # must not keep an old result
            self._abandoned.discard(helper)
            self._helper, self.error = helper, None
            self._changed.set()

    def publish(self, state: str | None) -> None:
        """None means that the result is not known."""
        option = OPTIONS[state] if state else UNKNOWN
        if option != self._option:
            self._option = option
            self._changed.set()

    async def run(self) -> None:
        try:
            while True:
                self._changed.clear()
                await self._write()
                try:
                    await asyncio.wait_for(
                        self._changed.wait(), RETRY if self.error else REPEAT
                    )
                except TimeoutError:
                    pass
        finally:
            # The app is stopping and nobody will be watching the hens.
            if self._helper:
                self._option = UNKNOWN
                await self._write()

    async def _write(self) -> None:
        for old in list(self._abandoned):
            try:
                await homeassistant.select_option(self._http, old, UNKNOWN)
            except homeassistant.HelperError:
                pass  # deleted meanwhile
            except (aiohttp.ClientError, TimeoutError):
                continue
            self._abandoned.discard(old)
        helper, option = self._helper, self._option
        if not helper:
            return
        try:
            await homeassistant.select_option(self._http, helper, option)
        except (homeassistant.HelperError, aiohttp.ClientError, TimeoutError) as e:
            error = str(e) or type(e).__name__
            if error != self.error:
                log.warning("Helper: %s", error)
            self.error = error
        else:
            self.error = None
            log.debug("%s = %s", helper, option)
