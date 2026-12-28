"""Entry point: web UI for ingress plus the background tasks."""

import asyncio
import json
import logging
import os
import signal
from pathlib import Path

import aiohttp
from aiohttp import web

from . import homeassistant
from .detector import Detector
from .output import HELPER_NAMES, OPTIONS, HelperOutput, helper_language
from .settings import Settings
from .tracker import Tracker

DATA = Path(os.environ.get("DATA_DIR", "/data"))
STATIC = Path(__file__).parent / "static"
INGRESS_IP = "172.30.32.2"
TRACKER = web.AppKey("tracker", Tracker)
HTTP = web.AppKey("http", aiohttp.ClientSession)


@web.middleware
async def ingress_only(request: web.Request, handler):
    # Home Assistant authenticates ingress users, everybody else is refused.
    if request.remote != INGRESS_IP and not os.environ.get("COOP_DEV"):
        raise web.HTTPForbidden
    return await handler(request)


@web.middleware
async def home_assistant_errors(request: web.Request, handler):
    try:
        return await handler(request)
    except (homeassistant.HelperError, aiohttp.ClientError, TimeoutError) as e:
        return web.json_response({"error": str(e) or type(e).__name__}, status=502)


async def index(_: web.Request) -> web.StreamResponse:
    return web.FileResponse(STATIC / "index.html", headers={"Cache-Control": "no-cache"})


async def status(request: web.Request) -> web.Response:
    return web.json_response(request.app[TRACKER].status())


async def frame(request: web.Request) -> web.Response:
    data = request.app[TRACKER].frame
    if data is None:
        raise web.HTTPNotFound
    return web.Response(
        body=data, content_type="image/jpeg", headers={"Cache-Control": "no-store"}
    )


async def choices(request: web.Request) -> web.Response:
    http = request.app[HTTP]
    return web.json_response(
        {
            "cameras": await homeassistant.cameras(http),
            "helpers": await homeassistant.helpers(
                http, lambda options: helper_language(options) is not None
            ),
        }
    )


async def create_helper(request: web.Request) -> web.Response:
    http = request.app[HTTP]
    language = request.query.get("language", "en")
    if language not in OPTIONS:
        raise web.HTTPBadRequest
    name = HELPER_NAMES[language]
    entity_id = await homeassistant.create_helper(
        http, name, list(OPTIONS[language].values())
    )
    return web.json_response({"id": entity_id, "name": name})


async def put_settings(request: web.Request) -> web.Response:
    tracker = request.app[TRACKER]
    try:
        tracker.update_settings(Settings.parse(await request.json()))
    except ValueError as e:
        return web.json_response({"error": str(e)}, status=400)
    return web.json_response(tracker.status())


async def main() -> None:
    options_file = DATA / "options.json"
    options = json.loads(options_file.read_text()) if options_file.exists() else {}
    logging.basicConfig(
        level=options.get("log_level", "info").upper(),
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    logging.getLogger("aiohttp.access").setLevel(logging.WARNING)

    # Home Assistant stops the app with SIGTERM; cancelling lets the output clean up.
    asyncio.get_running_loop().add_signal_handler(
        signal.SIGTERM, asyncio.current_task().cancel
    )

    async with homeassistant.client() as http:
        output = HelperOutput(http)
        tracker = Tracker(DATA / "settings.json", Detector(), http, output)

        app = web.Application(middlewares=[ingress_only, home_assistant_errors])
        app[TRACKER], app[HTTP] = tracker, http
        app.router.add_get("/", index)
        app.router.add_get("/api/status", status)
        app.router.add_get("/api/frame", frame)
        app.router.add_get("/api/choices", choices)
        app.router.add_post("/api/helper", create_helper)
        app.router.add_put("/api/settings", put_settings)
        runner = web.AppRunner(app)
        await runner.setup()
        await web.TCPSite(runner, port=int(os.environ.get("PORT", "8099"))).start()

        try:
            async with asyncio.TaskGroup() as tasks:
                tasks.create_task(output.run())
                tasks.create_task(tracker.run())
        finally:
            await runner.cleanup()


try:
    asyncio.run(main())
except (asyncio.CancelledError, KeyboardInterrupt):
    pass
