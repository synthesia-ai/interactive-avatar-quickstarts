# Synthesia Interactive Avatar — Hosted Room Quickstart

Talk to a [Synthesia Interactive Avatar](https://www.synthesia.io/features/avatars/interactive-avatars) in a room Synthesia hosts. You bring the agent, here a Python [LiveKit agent](https://docs.livekit.io/agents/) on OpenAI Realtime. Synthesia runs the room and the avatar. You don't need a LiveKit project, the LiveKit CLI or the avatar plugin: add three values to `.env` and run one command.

**How it works:**

1. You click **Start**. `server.py` starts a session with your deployment ID.
2. Synthesia starts the room and the avatar, and returns two tokens: a join-only `participantToken` for the browser, and an `agentToken` for your agent.
3. `server.py` starts the agent in `agent.py` with the agent token, and sends only the participant token to the browser.
4. The agent finds the avatar in the room and sends it its speech. The avatar publishes lip-synced video and audio, which the browser plays.

The avatar is usually in the room before your agent joins, so it appears within a few seconds.

## Prerequisites

- Python **3.10** or later
- **Synthesia** API key from a workspace with [Interactive Avatars](https://www.synthesia.io/features/avatars/interactive-avatars), with the `interactive_avatars:write` [scope](https://developers.synthesia.io/docs/scopes)
- An **API deployment** in Synthesia Studio set to **Synthesia hosts the call**, with an avatar picked. Copy its deployment ID, which starts with `dep_`.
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

Your backend starts the session and hands each token to the right place (`server.py`):

```python
resp = await http.post(
    "https://developers.synthesia.io/api/interactive-avatars/sessions",
    json={"deploymentId": SYNTHESIA_DEPLOYMENT_ID},
    headers={"Authorization": f"Bearer {SYNTHESIA_API_KEY}"},
)
conn = (await resp.json())["connection"]
asyncio.create_task(run_agent(conn["livekitUrl"], conn["agentToken"]))  # server-side only
return {"url": conn["livekitUrl"], "token": conn["participantToken"]}  # to the browser
```

Your agent joins with the agent token and sends its speech to the avatar (`agent.py`):

```python
await room.connect(livekit_url, agent_token)
avatar = ...  # the participant whose lk.publish_on_behalf attribute is this agent's identity
session.output.audio = DataStreamAudioOutput(
    room, destination_identity=avatar.identity, wait_remote_track=rtc.TrackKind.KIND_VIDEO
)
await session.start(agent=Agent(instructions=INSTRUCTIONS), room=room)
```

The avatar only lip-syncs speech it receives over this data stream, so don't publish the agent's audio as a track. The browser is a plain LiveKit client with no Synthesia-specific code.

## Make it yours

- **Personality**: edit `INSTRUCTIONS` and `GREETING` in `agent.py`.
- **Voice**: set `VOICE` in `agent.py` to an [OpenAI Realtime voice](https://platform.openai.com/docs/guides/realtime) that suits your avatar.
- **Avatar**: change it on your deployment in Studio. New sessions use it straight away, with no code change.
- **Models**: replace `llm=` with any [LiveKit Agents provider](https://docs.livekit.io/agents/models/), or an STT, LLM and TTS pipeline. Use each provider's own plugin and key. Models billed through LiveKit Inference need a LiveKit project of your own, which this route doesn't have.
- **Call limits**: set the session length (default 20 minutes) and inactivity timeout (default 5 minutes) on your deployment in Studio.

## Going to production

- **One agent per session.** This recipe runs each agent as a task inside `server.py`, which is fine for a demo. In production, run agents on your own workers, for example from a job queue, and give each one its session's `agentToken`.
- **Start the agent straight away.** The tokens expire 60 seconds after the session starts, and the session ends if nobody joins by its `joinBy` time. The agent leaves if the avatar or the user hasn't joined within 60 seconds.
- **Billing** starts when your agent joins and stops when the session ends. The agent leaves when the user does. If you change that, make sure every session still ends.
- **Protect `/session`** with your app's auth, because every call starts a session. Keep `SYNTHESIA_API_KEY` and the agent token on your server.
- **No LiveKit dashboard.** The room is in Synthesia's LiveKit project, not yours, so the LiveKit Cloud Agent Console and `python agent.py dev` don't apply. Test through the frontend, as above.
- **Pipecat** can't join a hosted room yet. To use [`pipecat-synthesia`](https://github.com/synthesia-ai/pipecat-synthesia), run your own LiveKit room.

See [Let Synthesia host the room](https://developers.synthesia.io/docs/ia-hosted-call) for the full API.

## Troubleshooting

The frontend shows the error code and detail from Synthesia. The server terminal logs the full response, including a `requestId` to quote to Synthesia support.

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
