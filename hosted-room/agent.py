"""The agent for one hosted-room session: joins the room Synthesia hosts and speaks through the avatar.

server.py starts one per session. No LiveKit project and no Synthesia plugin are needed.
"""

import asyncio
import logging
from collections.abc import Callable

from livekit import rtc
from livekit.agents import Agent, AgentSession, room_io, utils
from livekit.agents.types import ATTRIBUTE_PUBLISH_ON_BEHALF
from livekit.agents.voice.avatar import DataStreamAudioOutput
from livekit.plugins import openai

logger = logging.getLogger("hosted-room.agent")

INSTRUCTIONS = (
    "You are a friendly assistant, shown to the user as a video avatar. Keep replies to one or two "
    "short sentences. Speak English unless the user speaks another language, then match theirs."
)
GREETING = "Greet the user in one short sentence and ask how you can help."
VOICE = "ash"  # an OpenAI Realtime voice that suits the deployment's avatar

JOIN_TIMEOUT = 60  # seconds; the session's joinBy is 60 s after it starts


async def run_agent(livekit_url: str, agent_token: str) -> None:
    room = rtc.Room()
    await room.connect(livekit_url, agent_token)  # billing starts when the agent joins
    try:
        avatar = await asyncio.wait_for(_participant(room, _is_avatar(room)), JOIN_TIMEOUT)
        user = await asyncio.wait_for(_participant(room, _is_user), JOIN_TIMEOUT)
        logger.info("avatar %s and user %s are in the room", avatar.identity, user.identity)

        async with utils.http_context.open():  # plugins need this outside a LiveKit worker
            session = AgentSession(llm=openai.realtime.RealtimeModel(voice=VOICE))
            # The avatar takes the agent's speech over a data stream, not a published audio track.
            session.output.audio = DataStreamAudioOutput(
                room,
                destination_identity=avatar.identity,
                wait_remote_track=rtc.TrackKind.KIND_VIDEO,
            )
            ended = asyncio.Event()
            session.on("close", lambda _: ended.set())  # the user left
            room.on("disconnected", lambda *_: ended.set())  # Synthesia ended the session
            await session.start(
                agent=Agent(instructions=INSTRUCTIONS),
                room=room,
                room_options=room_io.RoomOptions(participant_identity=user.identity),
                record=False,
            )
            session.generate_reply(instructions=GREETING)
            await ended.wait()
            await session.aclose()
    except asyncio.TimeoutError:
        logger.warning("the avatar or the user didn't join in time; leaving so the session ends")
    finally:
        await room.disconnect()  # leaving ends billing
        logger.info("agent left the room")


def _is_avatar(room: rtc.Room) -> Callable[[rtc.RemoteParticipant], bool]:
    # The avatar marks itself as publishing on behalf of this agent.
    me = room.local_participant.identity
    return lambda p: p.attributes.get(ATTRIBUTE_PUBLISH_ON_BEHALF) == me


def _is_user(p: rtc.RemoteParticipant) -> bool:
    return p.kind == rtc.ParticipantKind.PARTICIPANT_KIND_STANDARD


async def _participant(
    room: rtc.Room, match: Callable[[rtc.RemoteParticipant], bool]
) -> rtc.RemoteParticipant:
    """Wait for the first remote participant that matches, including any already in the room."""
    found: asyncio.Future[rtc.RemoteParticipant] = asyncio.get_running_loop().create_future()

    def check(p: rtc.RemoteParticipant) -> None:
        if not found.done() and match(p):
            found.set_result(p)

    def on_attributes(_changed: dict, p: rtc.RemoteParticipant) -> None:
        check(p)

    room.on("participant_connected", check)
    room.on("participant_attributes_changed", on_attributes)
    try:
        for p in room.remote_participants.values():
            check(p)
        return await found
    finally:
        room.off("participant_connected", check)
        room.off("participant_attributes_changed", on_attributes)
