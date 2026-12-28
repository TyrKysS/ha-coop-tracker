"""Writes the result to a dropdown helper (input_select) in Home Assistant."""

import asyncio
import logging

import aiohttp

from . import homeassistant
from .logic import ALL, NONE, SOME

log = logging.getLogger(__name__)

UNKNOWN = "unknown"
# Automations depend on these values, so never change them. The language is given by the
# options of the selected helper, not by the language of the web UI.
OPTIONS = {
    "cs": {
        ALL: "Všechny na bidle",
        SOME: "Část na bidle",
        NONE: "Žádná na bidle",
        UNKNOWN: "Neznámý",
    },
    "en": {
        ALL: "All on roost",
        SOME: "Some on roost",
        NONE: "None on roost",
        UNKNOWN: "Unknown",
    },
}
HELPER_NAMES = {"cs": "Slepice na bidle", "en": "Hens on roost"}
# Repeated writes correct manual changes and keep `last_reported` fresh, which lets
# automations notice that the app has stopped.
REPEAT = 60
RETRY = 10


def helper_language(options: list[str]) -> str | None:
    """Language in which the helper offers all four values."""
    for language, texts in OPTIONS.items():
        if set(texts.values()) <= set(options):
            return language
    return None


class HelperOutput:
    def __init__(self, http: aiohttp.ClientSession) -> None:
        self._http = http
        self._helper = ""
        self._state = UNKNOWN
        self._abandoned: set[str] = set()
        self._changed = asyncio.Event()
        self.error: dict[str, str] | None = None

    def use(self, helper: str) -> None:
        if helper != self._helper:
            if self._helper:
                self._abandoned.add(self._helper)  # must not keep an old result
            self._abandoned.discard(helper)
            self._helper, self.error = helper, None
            self._changed.set()

    def publish(self, state: str | None) -> None:
        """None means that the result is not known."""
        state = state or UNKNOWN
        if state != self._state:
            self._state = state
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
                self._state = UNKNOWN
                await self._write()

    async def _select(self, helper: str, state: str) -> None:
        options = await homeassistant.helper_options(self._http, helper)
        language = helper_language(options)
        if language is None:
            raise homeassistant.HelperError(
                "options", f"{helper} does not have the required options"
            )
        await homeassistant.select_option(
            self._http, helper, OPTIONS[language][state]
        )

    async def _write(self) -> None:
        for old in list(self._abandoned):
            try:
                await self._select(old, UNKNOWN)
            except homeassistant.HelperError:
                pass  # deleted meanwhile
            except (aiohttp.ClientError, TimeoutError):
                continue
            self._abandoned.discard(old)
        helper, state = self._helper, self._state
        if not helper:
            return
        try:
            await self._select(helper, state)
        except (homeassistant.HelperError, aiohttp.ClientError, TimeoutError) as e:
            error = {"code": getattr(e, "code", ""), "text": str(e) or type(e).__name__}
            if error != self.error:
                log.warning("Helper: %s", error["text"])
            self.error = error
        else:
            self.error = None
            log.debug("%s = %s", helper, state)
