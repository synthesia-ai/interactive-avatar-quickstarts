# Synthesia Interactive Avatar — Quickstarts

Runnable recipes for [Synthesia Interactive Avatars](https://www.synthesia.io/features/avatars/interactive-avatars): photoreal, lip-synced avatars you can talk to in your browser.

Each recipe is self-contained, with its own README, dependencies, and `.env.example`, so you can copy a directory out and build on it directly.

| Recipe | What it shows |
| --- | --- |
| [`minimal/`](minimal/) | The smallest useful app: a Python LiveKit voice agent (STT → LLM → TTS) with the avatar integration in three lines. Start here. |
| [`rag/`](rag/) | A LiveKit agent grounded in a knowledge base (public Wikipedia out of the box, AWS Bedrock for your own corpus). It speaks only from retrieved source material. |
| [`tools/`](tools/) | LLM uses tools to fill a booking form in the browser as you speak, and your edits flow back to the agent: tool calling plus UI state sync over LiveKit data channels. |
| [`hosted-room/`](hosted-room/) | Synthesia hosts the room, so there's no LiveKit project to set up: your backend starts a session with a deployment ID, and your agent and the browser join with the tokens it returns. |

## Other ways to add the avatar

| You have | Use |
| --- | --- |
| A website, and no agent of your own | The [managed widget](https://developers.synthesia.io/docs/ia-website-widget): create it in Synthesia Studio (**Build in Studio**) and paste its snippet. No API key, LLM or backend needed. |
| A Node.js LiveKit agent | [`@livekit/agents-plugin-synthesia`](https://www.npmjs.com/package/@livekit/agents-plugin-synthesia): the same API as the Python plugin in `minimal/`, in camelCase. Install the version that matches your `@livekit/agents`. See the [plugin reference](https://developers.synthesia.io/docs/ia-livekit-plugin-reference). |
| A Pipecat bot | [`pipecat-synthesia`](https://github.com/synthesia-ai/pipecat-synthesia), with runnable examples for LiveKit, Daily and SmallWebRTC. See the [plugin reference](https://developers.synthesia.io/docs/ia-pipecat-plugin-reference). |
| Claude Code, Cursor or another coding agent | The [Synthesia skill](https://github.com/synthesia-ai/skills) picks the right route for your codebase and wires the avatar in. |

## Prerequisites

Every recipe needs a **Synthesia API key** for [Interactive Avatars](https://www.synthesia.io/features/avatars/interactive-avatars), with the `interactive_avatars:write` [scope](https://developers.synthesia.io/docs/scopes). `minimal/`, `rag/` and `tools/` also need a [**LiveKit Cloud**](https://cloud.livekit.io) project; `hosted-room/` needs an API deployment in Synthesia Studio instead. Each recipe's README lists everything else it needs: providers, keys, and how to run it.

## Optional noise reduction

The `minimal/`, `rag/` and `tools/` recipes support **Quail Voice Focus**, disabled by default. Enable it in noisy environments, such as open offices with background conversations, to help isolate your voice, improve transcription, and reduce unwanted interruptions.

Install the optional official LiveKit plugin and set `QUAIL_ENABLED=true`. Models are bundled, and authentication and voice-isolation billing use your existing LiveKit Cloud account. Setup and pricing details are documented in each recipe: [minimal](minimal/README.md#optional-quail-voice-focus), [RAG](rag/README.md#optional-quail-voice-focus), and [tools](tools/README.md#optional-quail-voice-focus).
