# Synthesia Interactive Avatar — Hosted Room Quickstart

Talk to a [Synthesia Interactive Avatar](https://www.synthesia.io/features/avatars/interactive-avatars) in a room Synthesia hosts. You bring the agent (a Python [LiveKit agent](https://docs.livekit.io/agents/) on OpenAI Realtime); Synthesia runs the room and avatar. No LiveKit project, LiveKit CLI or avatar plugin: add three values to `.env` and run one command.

**How it works:**

1. You click **Start**. `server.py` starts a session with your deployment ID.
2. Synthesia starts the room and the avatar, and returns two tokens: a join-only `participantToken` for the browser, and an `agentToken` for your agent.
3. `server.py` starts the agent with the agent token and sends the browser only the participant token.
4. The agent finds the avatar in the room and sends it its speech. The avatar publishes lip-synced video and audio, which the browser plays.

## Prerequisites

- Python **3.10** or later (tested on 3.12)
- **Synthesia** API key from a workspace with [Interactive Avatars](https://www.synthesia.io/features/avatars/interactive-avatars), with the `interactive_avatars:write` [scope](https://developers.synthesia.io/docs/scopes)
- A **deployment** in Synthesia Studio: **Build with API → Synthesia hosts the room**, with an avatar picked. Copy its deployment ID, which starts with `dep_`.
- **OpenAI** API key with Realtime access, from [platform.openai.com](https://platform.openai.com/api-keys)

## Run it

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

cp .env.example .env   # add your Synthesia key, deployment ID and OpenAI key
python server.py       # frontend at http://localhost:8080
```

Open <http://localhost:8080>, click **Start**, and allow the microphone. The avatar appears and greets you. Say hello. Click **Stop** to end the session.

## The integration

`server.py` (abridged):

```python
resp = await http.post(
    "https://developers.synthesia.io/api/interactive-avatars/sessions",
    json={"deploymentId": SYNTHESIA_DEPLOYMENT_ID},
    headers={"Authorization": f"Bearer {SYNTHESIA_API_KEY}"},
)
conn = (await resp.json())["connection"]
running_agents.add(asyncio.create_task(run_agent(conn["livekitUrl"], conn["agentToken"])))
return {"url": conn["livekitUrl"], "token": conn["participantToken"]}  # to the browser
```

`agent.py` (abridged):

```python
await room.connect(livekit_url, agent_token)
avatar = ...  # the participant whose lk.publish_on_behalf attribute is this agent's identity
session.output.audio = DataStreamAudioOutput(
    room, destination_identity=avatar.identity, wait_remote_track=rtc.TrackKind.KIND_VIDEO
)
await session.start(agent=Agent(instructions=INSTRUCTIONS), room=room)
```

The avatar only lip-syncs speech sent over this data stream, so don't publish the agent's audio as a track. The browser needs no Synthesia-specific code.

## Make it yours

- **Personality**: edit `INSTRUCTIONS` and `GREETING` in `agent.py`.
- **Voice**: set `VOICE` in `agent.py` to an [OpenAI Realtime voice](https://platform.openai.com/docs/guides/realtime) that suits your avatar.
- **Avatar**: change it on your deployment in Studio. New sessions use it straight away, with no code change.
- **Models**: replace `llm=` with any [LiveKit Agents provider](https://docs.livekit.io/agents/models/) or an STT/LLM/TTS pipeline, using its own plugin and key. LiveKit Inference models need your own LiveKit project.
- **Call limits**: set the session length (default 20 minutes) and inactivity timeout (default 5 minutes) on your deployment in Studio.

## Going to production

- **Run agents on workers.** Each session needs its own agent. `server.py` runs them as tasks, which is fine for a demo; in production, hand each `agentToken` to a worker (for example via a job queue).
- **Start the agent straight away.** The tokens expire 60 seconds after the session starts. The agent leaves if the avatar and the user haven't both joined within 60 seconds of it starting.
- **Always leave.** Billing runs while your agent is in the room. The agent leaves when the user does, including a closed or crashed tab; keep that if you change it.
- **Protect `/session`** with your app's auth and a cap on concurrent sessions (this recipe's `MAX_SESSIONS`): every call starts a session. Keep `SYNTHESIA_API_KEY` and the agent token on your server.
- **No LiveKit dashboard.** The room is in Synthesia's LiveKit project, so the Agent Console and `python agent.py dev` don't apply. Test through the frontend.
- **Pipecat** can't join a hosted room yet. To use [`pipecat-synthesia`](https://github.com/synthesia-ai/pipecat-synthesia), run your own LiveKit room.

See [Let Synthesia host the room](https://developers.synthesia.io/docs/ia-hosted-call) for the full API.

## Troubleshooting

The frontend shows Synthesia's error code and detail; the server terminal logs the full response, including a `requestId` for support.

| Symptom | Likely cause / fix |
| --- | --- |
| `unauthenticated` | API key invalid or expired. |
| `401` or `403` with a valid key | The key lacks the `interactive_avatars:write` scope. |
| `unknown_reference` | `SYNTHESIA_DEPLOYMENT_ID` doesn't exist, isn't an API deployment, or is in another workspace. |
| `feature_not_in_plan`, `quota_exceeded` or `no_credit` | Your plan doesn't include Interactive Avatars, or your workspace is out of credit. |
| `concurrency_limit` | All of your plan's concurrent sessions are in use. A slot can stay taken for a few minutes after a session ends, so wait and retry. |
| `deployment_disabled`, `configuration_not_published` or `configuration_invalid` | Check the deployment in Studio. |
| Avatar never appears | The browser joined after `joinBy`, or the agent failed. Check the server terminal. |
| Avatar appears but never speaks | The agent can't reach OpenAI: check `OPENAI_API_KEY` and Realtime access in the server terminal. |
