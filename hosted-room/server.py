"""Hosted-room frontend host: starts a Synthesia session per visit and runs its agent.

Run: python server.py, then open http://localhost:8080
"""

import asyncio
import logging
import os
from pathlib import Path

import aiohttp
from aiohttp import web
from dotenv import load_dotenv

from agent import run_agent

load_dotenv(dotenv_path=Path(__file__).parent / ".env")
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
logger = logging.getLogger("hosted-room.server")

SESSIONS_URL = "https://developers.synthesia.io/api/interactive-avatars/sessions"
running_agents: set[asyncio.Task] = set()  # keeps each session's agent task alive


async def session(request: web.Request) -> web.Response:
    # UNAUTHENTICATED, so demo-only: the server binds localhost, but a real deployment must
    # put this behind your app's auth. Each call starts a billable session.
    async with (
        aiohttp.ClientSession() as http,
        http.post(
            SESSIONS_URL,
            json={"deploymentId": os.environ["SYNTHESIA_DEPLOYMENT_ID"]},
            headers={"Authorization": f"Bearer {os.environ['SYNTHESIA_API_KEY']}"},
        ) as resp,
    ):
        body = await resp.json(content_type=None)
        if resp.status != 201:
            # Errors are problem+json: quote requestId to Synthesia support.
            logger.error("session start failed: HTTP %s %s", resp.status, body)
            detail = body.get("detail") or body.get("title") or f"HTTP {resp.status}"
            return web.json_response({"error": f"{body.get('code')}: {detail}"}, status=502)

    conn = body["connection"]
    logger.info("session %s started; join by %s", body["id"], conn["joinBy"])
    # The agent token stays on this server. The browser only gets the join-only participant token.
    task = asyncio.create_task(run_agent(conn["livekitUrl"], conn["agentToken"]))
    running_agents.add(task)
    task.add_done_callback(_agent_done)
    return web.json_response({"url": conn["livekitUrl"], "token": conn["participantToken"]})


def _agent_done(task: asyncio.Task) -> None:
    running_agents.discard(task)
    if not task.cancelled() and task.exception():
        logger.error("agent failed", exc_info=task.exception())


async def index(request: web.Request) -> web.FileResponse:
    # no-store so the browser never serves a stale page during development.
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

if __name__ == "__main__":
    web.run_app(app, host="127.0.0.1", port=8080)  # localhost only, not your LAN
