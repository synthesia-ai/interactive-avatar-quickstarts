"""Hosted-room server: starts a Synthesia session and its agent per visit.

Run: python server.py, then open http://localhost:8080
"""

import asyncio
import logging
import os
import sys
from pathlib import Path

import aiohttp
from aiohttp import web
from dotenv import load_dotenv

from agent import run_agent

load_dotenv(dotenv_path=Path(__file__).parent / ".env")
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
logger = logging.getLogger("hosted-room.server")

PORT = 8080
ALLOWED_ORIGINS = {f"http://localhost:{PORT}", f"http://127.0.0.1:{PORT}"}
REQUIRED_ENV = ("SYNTHESIA_API_KEY", "SYNTHESIA_DEPLOYMENT_ID", "OPENAI_API_KEY")
SESSIONS_URL = "https://developers.synthesia.io/api/interactive-avatars/sessions"
MAX_SESSIONS = 2  # limits spend if the demo is exposed; two tabs still work
running_agents: set[asyncio.Task] = set()  # keeps agent tasks referenced
start_lock = asyncio.Lock()  # one start at a time, so a burst can't overshoot the cap


async def session(request: web.Request) -> web.Response:
    # Unauthenticated: demo only. Add auth before deploying; each call starts a billable session.
    origin = request.headers.get("Origin")
    if origin and origin not in ALLOWED_ORIGINS:  # stops other sites' pages starting sessions
        return web.json_response({"error": "cross-site request refused"}, status=403)
    async with start_lock:
        if len(running_agents) >= MAX_SESSIONS:
            error = "too many sessions running; try again shortly"
            return web.json_response({"error": error}, status=429)
        try:
            async with (
                aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=15)) as http,
                http.post(
                    SESSIONS_URL,
                    json={"deploymentId": os.environ["SYNTHESIA_DEPLOYMENT_ID"]},
                    headers={"Authorization": f"Bearer {os.environ['SYNTHESIA_API_KEY']}"},
                ) as resp,
            ):
                body = await resp.json(content_type=None)
        except (aiohttp.ClientError, asyncio.TimeoutError, ValueError) as e:
            logger.error("session start failed: %r", e)
            error = "Synthesia request failed; see server log"
            return web.json_response({"error": error}, status=502)
        if resp.status != 201:
            logger.error("session start failed: HTTP %s %s", resp.status, body)  # quote requestId
            detail = body.get("detail") or body.get("title")
            return web.json_response({"error": f"{body.get('code')}: {detail}"}, status=502)

        conn = body["connection"]
        logger.info("session %s started; join by %s", body["id"], conn["joinBy"])
        # agentToken never leaves the server.
        task = asyncio.create_task(run_agent(conn["livekitUrl"], conn["agentToken"]))
        running_agents.add(task)
        task.add_done_callback(_agent_done)
    return web.json_response({"url": conn["livekitUrl"], "token": conn["participantToken"]})


def _agent_done(task: asyncio.Task) -> None:
    running_agents.discard(task)
    if not task.cancelled() and task.exception():
        logger.error("agent failed", exc_info=task.exception())


async def _stop_agents(_app: web.Application) -> None:
    # Each agent leaves its room, so no session keeps billing.
    tasks = list(running_agents)
    for task in tasks:
        task.cancel()
    await asyncio.gather(*tasks, return_exceptions=True)


async def index(request: web.Request) -> web.FileResponse:
    return web.FileResponse(
        Path(__file__).parent / "index.html",
        headers={"Cache-Control": "no-store"},
    )


async def favicon(request: web.Request) -> web.FileResponse:
    return web.FileResponse(Path(__file__).parent / "favicon.png")


app = web.Application()
app.router.add_get("/", index)
app.router.add_get("/favicon.png", favicon)
app.router.add_post("/session", session)
app.on_shutdown.append(_stop_agents)

if __name__ == "__main__":
    if missing := [k for k in REQUIRED_ENV if not os.getenv(k)]:
        sys.exit(f"Missing from .env: {', '.join(missing)}")
    web.run_app(app, host="127.0.0.1", port=PORT)  # localhost only, not your LAN
