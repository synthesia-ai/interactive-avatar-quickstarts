# Synthesia Interactive Avatar — Minimal Quickstart

The smallest useful [Synthesia Interactive Avatar](https://www.synthesia.io/features/avatars/interactive-avatars) app: a Python [LiveKit agent](https://docs.livekit.io/agents/) you can talk to, rendered as a photoreal, lip-synced avatar in your browser. Drop in three API keys and go.

**How it works:** the agent listens with Cartesia Ink-2 STT, thinks with OpenAI Realtime used as a text-only streaming brain, and speaks with Cartesia Sonic TTS. Both Cartesia models run through [LiveKit Inference](https://docs.livekit.io/agents/models/), billed to your LiveKit account, so you don't need a Cartesia key. The Synthesia plugin reroutes that speech to a hosted avatar worker, which joins the LiveKit room as a regular participant publishing lip-synced video. The frontend is a plain LiveKit client with no Synthesia-specific code.

**Latency:** `realtime_preflight.py` hides ~0.3–0.5 s per turn by starting the Realtime reply on the eager end-of-turn transcript. Look for `Adopting realtime preflight speculation` in the logs; disable with `REALTIME_PREFLIGHT_ENABLED=false`.

## Prerequisites

- Python **3.10–3.14**
- **LiveKit Cloud** project (free tier works) from [cloud.livekit.io](https://cloud.livekit.io)
- [**LiveKit CLI**](https://github.com/livekit/livekit-cli#installation) (`brew install livekit-cli`)
- **Synthesia** API key ([Interactive Avatars](https://www.synthesia.io/features/avatars/interactive-avatars))
- **OpenAI** API key from [platform.openai.com](https://platform.openai.com/api-keys)

## Run it

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

lk cloud auth                            # link your LiveKit project
lk app env --write --destination .env    # writes LiveKit credentials, prompts for the rest

python agent.py dev    # terminal 1: the agent worker
python server.py       # terminal 2: frontend at http://localhost:8080
```

Without the CLI: create an API key under **Settings → API Keys** in your LiveKit project, `cp .env.example .env`, and fill in the values.

Open <http://localhost:8080>, click **Start**, and allow the microphone. You join the room, the agent connects, the avatar joins and publishes video (cold starts can take longer), and then it greets you. Say hello.

> Don't use `python agent.py console`. It runs a mock room and the avatar will silently never appear. Always test through a real room, like this frontend.

## Optional: Quail Voice Focus

**Quail is disabled by default.** In noisy environments, such as an open office with background conversations, enabling [Quail Voice Focus](https://docs.ai-coustics.com/models/voice-focus/quail-voice-focus) can help isolate your voice, improve transcription, and reduce unwanted interruptions.

This option uses the official `livekit-plugins-ai-coustics` plugin with `QUAIL_VF_L` (Voice Focus **2.2 L**, bundled in version 0.3.2). It runs on the agent worker before the existing Silero VAD and transcription. The plugin includes the models and uses your existing LiveKit Cloud credentials; no separate ai-coustics key or model download is needed. Voice isolation incurs an [additional LiveKit charge](https://docs.livekit.io/transport/media/noise-cancellation/#voice-isolation).

From this recipe's directory, with its virtual environment activated:

1. Install the optional dependencies:

   ```bash
   pip install -r requirements-quail.txt
   ```

2. Enable it in `.env`:

   ```dotenv
   QUAIL_ENABLED=true
   ```

Restart `python agent.py dev`. The agent logs `Quail Voice Focus configured via LiveKit Cloud` when it attaches the processor. If the optional plugin cannot be imported or configured, the agent logs a warning and continues without Quail. The plugin also logs authentication or processing failures and passes audio through.

Set `QUAIL_ENABLED=false` and restart to disable it. The normal install and default run do not need the Quail package.

## The integration, in three lines

Everything avatar-specific in `agent.py` is:

```python
from livekit.plugins import synthesia

avatar = synthesia.AvatarSession(synthesia.AvatarConfig(avatar_ids=[AVATAR_ID]))
await avatar.start(session, room=ctx.room)   # before session.start() — order matters
```

The agent produces speech exactly as it always does; the plugin intercepts `session.output.audio` and the avatar lip-syncs it. The plugin ships on PyPI as [`livekit-plugins-synthesia`](https://pypi.org/project/livekit-plugins-synthesia/); see the [LiveKit plugin docs](https://docs.livekit.io/agents/models/avatar/plugins/synthesia/) for its full API. That means you can swap any STT/LLM/TTS providers in `AgentSession` and the avatar lines never change.

## Make it yours

All in `agent.py`:

- **Personality**: edit `INSTRUCTIONS`.
- **Voice**: set `CARTESIA_VOICE_ID` to any [Cartesia library voice](https://play.cartesia.ai/voices) (a free account is enough to browse; usage bills via LiveKit Inference).
- **Custom / cloned voices**: LiveKit Inference only serves Cartesia's public library, so a [voice cloned](https://docs.cartesia.ai/build-with-cartesia/capability-guides/clone-voices) in your own Cartesia account needs the direct plugin instead: get a Cartesia API key, add `CARTESIA_API_KEY=` to `.env`, change `requirements.txt` to `livekit-agents[cartesia,openai,silero]`, and swap the `tts=` line to `cartesia.TTS(model="sonic-3.6", voice=CARTESIA_VOICE_ID)` (adding `cartesia` to the `livekit.plugins` import). TTS then bills to your Cartesia account rather than LiveKit.
- **Avatar**: set `AVATAR_ID` to the Interactive ID of a synthetic or Personal avatar your workspace can use. In Synthesia Studio, open the avatar's `•••` menu and choose **Copy Interactive ID**. Stock actor-based avatars such as Ryan or Ada can't be used as interactive avatars on any plan.
- **Models**: swap the `stt=` / `llm=` / `tts=` lines for any [LiveKit-supported provider](https://docs.livekit.io/agents/models/). Preflight is a no-op for non-Realtime models.

`server.py` mints room tokens with `sync_streams=True` (keeps the avatar's audio and video in sync in the browser) and a `RoomAgentDispatch` matching the worker's `agent_name`. Dispatch is explicit, so without it the agent never joins, and without `agent_name` the worker would join *every* room in your LiveKit project. Keep both when you build your own token endpoint, and keep `SYNTHESIA_API_KEY` server-side: it's a workspace-bound secret that must never reach frontend code.

## Troubleshooting

| Symptom | Likely cause / fix |
| --- | --- |
| `SynthesiaError` with `type` `AUTH` | API key invalid or expired. |
| `SynthesiaError` with `type` `FEATURE_NOT_IN_PLAN` | Your Synthesia workspace's plan doesn't include Interactive Avatars. |
| `SynthesiaError` with `type` `LIVEKIT_CREDENTIALS_REJECTED` | `LIVEKIT_URL` and `LIVEKIT_API_KEY`/`LIVEKIT_API_SECRET` aren't from the same LiveKit project. Re-run `lk app env --write --destination .env`. |
| `SynthesiaError` with `type` `UNKNOWN_AVATAR` | `AVATAR_ID` isn't a usable Interactive ID: it's a stock actor-based avatar, it hasn't finished converting to an interactive avatar, or it isn't in your plan. |
| `SynthesiaError` with `type` `QUOTA_EXCEEDED` | Minute or concurrent-session cap hit. |
| `SynthesiaError` with `type` `TIMEOUT` | Cold start took too long. Retry; the agent already waits 60 s and retries transient errors. |
| Avatar never appears, no error | You're in `console` mode, `avatar.start()` ran after `session.start()`, or the token lacks the `RoomAgentDispatch` room config. |
| Browser connects but the agent log shows `CERTIFICATE_VERIFY_FAILED` | Corporate TLS inspection. `agent.py` already calls `truststore.inject_into_ssl()` so Python trusts the OS certificate store; make sure the proxy's root CA is installed there, and don't set `SSL_CERT_FILE`. See [Corporate proxies](https://github.com/synthesia-ai/skills/blob/main/skills/synthesia-interactive-avatar/references/api-and-troubleshooting.md#corporate-proxies-and-tls-inspection). |
| Avatar joins but doesn't lip-sync | Something reassigned `session.output.audio` after the avatar attached. |
