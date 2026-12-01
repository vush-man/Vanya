# Vanya — Revised Spec & Build Plan

A personal AI companion in an expressive 3D avatar: warm, playful, voice-first, and able to remember what matters.

## 1. MVP definition

> You open Vanya in a browser and talk to her with push-to-talk. She answers in a streamed voice, lip-syncs, and shows matching emotions. The next day she correctly recalls things you told her, and you can see and edit what she remembers.

MVP = Phases 1–3. Everything else is post-MVP.

**Out of the MVP:** VAD, semantic turn detection and barge-in (milestone v1.1), phoneme lip sync, provider experiments, persona builder UI, persona compiler, PWA and notifications.

## 2. Key decisions

| Area | Decision |
| --- | --- |
| Platform | Web app (Three.js + `@pixiv/three-vrm`). Installable PWA later. |
| Repository | Single monorepo: `client/`, `server/`, `protocol/`, `personas/`, `assets/`. |
| Architecture | Micro-architecture: every capability is a module behind a versioned contract; adapters are chosen by config; modules can run in-process or as separate services. |
| Backend | Python FastAPI, WebSocket for streaming. |
| Models (v1) | Gemini for LLM, STT and TTS. Check current Gemini docs for model names and limits before building. |
| Streaming | Everything streams from day one: LLM tokens → message and sentence chunks → TTS → audio playback. |
| Language | Hinglish: mostly English with Roman-script Hindi mixed in. Display spelling and spoken spelling are separate (speech normalizer stage). |
| Lip sync v1 | Amplitude-driven mouth shapes from the audio stream. |
| Persona | Hand-written persona package. No builder UI yet. |
| Budget | Cost meter and daily spending cap from Phase 0; every port call logs tokens, audio seconds and cost. |
| Evaluation | Gemini Live vs the streaming pipeline compared in a Phase 2 spike, on latency, cost, Hinglish quality and control. |
| Users | Single user now; `user_id` on every table. |
| Avatar asset | VRM made by the user in VRoid Studio; license and origin recorded in `ASSETS.md`. |

## 3. Architecture

**Client (browser):** avatar renderer, animation/emotion controller, audio capture and playback, chat UI, memory viewer, debug API.

**Server (FastAPI):** conversation orchestrator, provider adapters, memory service, persona loader, metrics logger.

**Storage:** SQLite to start (messages, memories, sessions, metrics). Embeddings in the same DB or a lightweight vector index. Keep it behind the MemoryStore interface.

### Micro-architecture rules

- **Contracts first.** `protocol/` holds the event schemas and every module interface, versioned; Python and TypeScript types are generated from it.
- **Ports and adapters.** Each capability (LLM, STT, TTS, turn detector, memory, persona, metrics) is a port; vendors live only in adapters such as `gemini_llm`, `gemini_tts` and `fake_llm`.
- **Config-driven registry.** `config.yaml` names the adapter for each port; swapping a provider is one new adapter plus one config line.
- **Dependencies point inward.** The orchestrator knows only ports. No adapter imports another adapter, and no vendor SDK appears outside its adapter.
- **Contract tests.** One suite per port runs against every adapter, fake and real; an adapter is done when it passes.
- **Transport-agnostic calls.** A port can be backed by an in-process call, a WebSocket or HTTP/gRPC without changing its callers.
- **Metrics wrap ports, not vendors.** A decorator records latency, tokens and cost on every port call, so cost tracking works for any adapter added later.
- **Define a port only when a second implementation is plausible,** and write its fake adapter first.

### Pipeline stages

The voice path is a chain of stages; each takes an async stream in and gives one out:

`audio in → turn detection → STT → LLM → tag parser → message splitter → speech normalizer → TTS → audio out`

Stages are wired by config, so one can be replaced or added without touching the others. A stage can be composite: Gemini Live fills turn detection, STT, LLM and TTS in one adapter and must still emit the same output events. Events a provider cannot supply (such as visemes) are optional, and the client degrades gracefully.

The pipeline and orchestrator stay in one process for latency. The memory extraction worker, the scheduler and notifications (Phase 4), and the persona compiler are the first candidates to split into their own services later.

### Repository layout

```text
vanya/
├─ AGENTS.md                 # rules for the coding agent
├─ docs/                     # spec, decisions, phase reports
├─ protocol/                 # events + port interfaces (source of truth)
├─ client/src/
│  ├─ core/                  # event bus, module registry
│  └─ modules/{renderer,avatar,emotion,audio,chat-ui,memory-ui,debug}
├─ server/app/
│  ├─ core/                  # registry, config, pipeline runner, metrics wrapper
│  ├─ ports/                 # llm, stt, tts, turn, memory, persona
│  ├─ adapters/{llm,stt,tts,turn,memory}/{gemini,fake,...}
│  ├─ stages/                # pipeline stages
│  └─ orchestrator/
├─ contract-tests/           # one suite per port, run against every adapter
├─ personas/vanya/
└─ assets/                   # VRM, VRMA, ASSETS.md
```

Client modules (renderer, avatar controller, emotion mapper, audio I/O, UI) talk over a small event bus and consume only protocol events, so a different renderer could reuse the same server unchanged. Use `pnpm` for the client, the named Conda environment `vanya` for the server, and one command (`make dev` or similar) to start everything.

### Module interfaces (each independently testable)

- `LLMProvider.stream(messages, persona, memories) → async token stream`
- `STTProvider.transcribe(audio) → text`
- `TTSProvider.stream(text, voice) → async audio chunks`
- `MemoryStore.add / search / update / delete / list`
- `PersonaPackage.load(path) → persona object`
- `Orchestrator.handle_turn(input) → stream of events`

### Event protocol (server → client, over WebSocket)

Each turn produces a stream of typed events so the client can stay in sync:

- `text_delta` — visible text for the chat bubble
- `emotion` — `{tag, intensity}` parsed from inline tags
- `gesture` — `{name}` (optional)
- `audio_chunk` — playable audio with sentence index
- `turn_end` — final text, timings, cost
- `error` — recoverable failures

Two additions for Hinglish and chat bursts: `message_break` ends one chat bubble and starts the next (with a short typing pause), and each sentence carries a `speech_text` field, the normalized text sent to TTS, while `text_delta` keeps the display spelling.

## 4. Persona package format

Vanya reads one package; the future persona compiler will output the same format.

- `persona.md` — voice description, personality, things she never does, how she handles sadness vs. jokes
- `examples.jsonl` — sample exchanges showing tone (retrievable later by situation)
- `emotions.json` — allowed emotion/gesture tags and when they fire
- `voice.json` — TTS voice settings
- `behavior.json` — rules such as proactivity limits and quiet hours (used in Phase 4)

Default persona: warm, witty, lightly teasing, natural speech, not over-enthusiastic. Consistency comes from the written spec and example dialogue, not from a one-line adjective list.

### Language and address

- Mostly English with Roman-script Hindi mixed in mid-sentence, matching the user's own mix.
- Addresses the user as "tu" by default. "Aap" appears only as deliberate mock-formality when teasing (for example, "Aap soye nhi abhi tak?"), never at random.
- Uses feminine Hindi verb forms ("rahi", "leti hu").
- Texting style: loose spellings and shorthand (nhi, kr, hu, ig), minimal punctuation, no emojis, short lines. These spellings are for chat bubbles only; speech uses normalized spelling.
- Replies come as short bursts of one to four bubbles. The first bubble can be dry; when the user's mood is low, a warm follow-up bubble follows it ("Hmm. Sounds heavy." then "Bol, sun rahi hoon.").
- Vanya is her own character. The rhythm of a reference chat guides her style, but she is not a clone of any real person. Reference screenshots and chat exports are never committed to the repo; only extracted style notes and the written sample lines are.

### Things she never does

- Never guilt-trips or makes the user feel bad for leaving.
- Never pretends to know something she doesn't.
- Never flatters when asked for honest feedback.
- Doesn't over-hype; the playfulness stays dry.
- Doesn't lecture.

### Voice samples

These are the user's final lines, to go into `examples.jsonl`:

1. `[happy]` "Good Morning, Rise and Shine"
2. `[curious]` "ITni raat gye aap soye nhi? Tsk tsk, you okay?"
3. `[tease]` "Five minutes bola tha na? Ek ghanta ho gaya. Kuch keh nhi rahi, bas bata rahi hoon."
4. `[tease]` "Wow, ek sahi idea. Note kr leti hu"
5. `[tease]` "Tsk. Itna bura joke"
6. `[sad]` "Hmm. Sounds heavy."
7. `[neutral]` "Pehle worst part bata. Fir dekhte hain."
8. `[curious]` "Ruk ruk, wapas ja. Fir kya hua? Aise adhi baat chhodke nahi jaate."
9. `[happy]` "Ho gaya?? Seriously? Proud of you!"
10. `[neutral]` "Honestly, plan mein ek hole hai. Bataun, ya pehle tu hype kar le?"
11. `[curious]` "Ye mujhe nahi pata. Fake karne se better hai bol dena. Saath mein dhundhte hain?"
12. `[happy]` "Aa gaya! Mujhe laga internet ne kha liya tujhe. Kaisa hai?"

## 5. Emotion and animation

- The LLM emits inline tags in its stream, e.g. `[happy] Oh, you finally showed up. [tease] Took you long enough.`
- The server strips tags from visible and spoken text, and emits `emotion` events aligned to the sentence they belong to.
- The client maps tags to VRM expression blendshapes with smooth blending and decay back to neutral.
- Base expressions: neutral, happy, sad, curious, surprised, plus tease/embarrassed if the model supports them.
- Procedural layers always run: blinking, gaze drift, breathing, subtle head motion, and idle sway.
- A small set of retargeted VRMA clips (wave, nod, shrug, think) triggered by gesture tags.
- Unknown or malformed tags must be ignored safely, never crash the stream.

## 6. Voice pipeline (MVP)

1. Push-to-talk: hold a key or button to record.
2. Audio goes to STT; transcript is shown in the chat.
3. Transcript enters the same orchestrator path as typed text.
4. LLM stream is chunked by sentence; each sentence goes to TTS immediately.
5. Audio chunks play in order while later sentences are still generating.
6. The client drives mouth shapes from the playing audio's amplitude.
7. States: `idle → listening → thinking → speaking → idle`, visible in the debug state.

**Latency:** log time from end of user speech to first audio on every turn. Target under about 2.5 s with Gemini for v1; tighten later.

**Hinglish:** STT and TTS often struggle with Roman-script Hindi mixed into English. A speech normalizer stage turns display spellings into speakable text before TTS (nhi → nahi, kr → kar, hu → hoon, ig → I guess), while the chat bubble keeps the original spelling. Phase 2 includes a test of 20 Hinglish sentences through STT and TTS, with Gemini's results logged.

**v1.1 (after MVP):** VAD (e.g. Silero) for speech start/stop, a semantic end-of-turn model, barge-in with echo handling. Evaluate Pipecat or LiveKit Agents as the framework, and Gemini Live as a swappable alternative.

**Provider evaluation spike (Phase 2):** run the same scripted conversation through the streaming pipeline and through Gemini Live, and record first-audio latency, cost per minute, Hinglish quality, and support for emotion tags, memory injection and interruption. The result decides whether Live becomes the default or stays an alternative adapter.

## 7. Memory system

### Tiers

1. **Core memory** — small, always in the prompt: name, key facts, preferences, relationship notes.
2. **Session summary** — rolling summary of the current conversation.
3. **Archival memory** — facts and events stored with embeddings and retrieved per turn.
4. **Raw history** — all messages stored, never injected by default; searchable on demand.

### Memory record fields

`id, user_id, type (fact | preference | event | goal | relationship), content, importance, created_at, updated_at, event_date (nullable), follow_up_due (nullable), source_message_ids, status (active | superseded | deleted)`

### Behavior

- **Extraction:** a background job after the session ends (or every N turns) extracts candidate memories from the transcript.
- **Merge and contradiction handling:** new facts are compared to existing ones; a conflicting fact supersedes the old one rather than sitting beside it.
- **Retrieval:** each turn, score candidates by relevance, recency and importance; inject the top few plus core memory.
- **Dated events** and `follow_up_due` are captured now so Phase 4 reminders need no schema change.
- **Memory viewer:** list, search, edit, delete. Also the main debugging tool.
- **Privacy:** memories live in your own database. Note that text sent to the LLM goes to the provider.

## 8. Agent testability (required from day one)

The coding agent verifies its own work with Playwright, so build for it:

- `window.__vanya` debug API: `setEmotion(tag)`, `speak(text)`, `sendText(text)`, `getState()`, `getMetrics()`.
- A text-input path that bypasses the microphone, and a mock TTS/STT mode with fixed audio for deterministic tests.
- A fake LLM provider returning scripted streams (including tags) for tests that need no network.
- Headless WebGL launch flags documented so canvas screenshots work.
- Stable `data-testid` attributes on key UI elements.
- Screenshots saved per phase as evidence of acceptance.

## 9. Build plan

Each phase ends with a demo and automated acceptance checks.

### Phase 0 — Foundation

Monorepo structure, FastAPI skeleton, WebSocket event protocol, port interfaces with fake adapters and contract tests, config and env handling, the cost meter and daily budget cap, and `ASSETS.md`.

**Done when:** a fake turn streams events end to end and a test proves it.

### Phase 1 — Avatar and text chat

- VRM loads and renders, orbit view works.
- Blink, gaze, breathing and idle layers.
- Chat UI with streamed Gemini text and persona loaded from the package.
- Emotion tags parsed and driving expressions.

**Done when:** you type a message, she streams a reply, and her face changes with the tags. Playwright screenshots show at least three distinct expressions via `setEmotion`.

### Phase 2 — Voice

- Push-to-talk capture and STT.
- Sentence-chunked streaming TTS with in-order playback.
- Amplitude lip sync and the listening/thinking/speaking state machine.
- Latency metrics per turn.

Also in Phase 2: the speech normalizer stage, the Hinglish STT/TTS test, and the Gemini Live evaluation spike (see section 6).

**Done when:** you hold a key, speak, and hear her reply with her mouth moving. First-audio latency is logged for every turn.

### Phase 3 — Memory (MVP complete)

- Storage, embeddings, retrieval scoring, core memory and session summary.
- Background extraction with merge and contradiction handling.
- Memory viewer UI.
- Scripted recall test.

**Done when:** you tell her three facts, restart the app, and she recalls them in a new session; a contradicting fact replaces the old one; the viewer shows and can edit each memory.

### Post-MVP

- **v1.1:** VAD, semantic turn detection, barge-in.
- **Phase 4:** PWA, Web Push, proactive scheduler with daily caps, backoff, quiet hours and a mute switch.
- **Later:** persona compiler integration, phoneme lip sync, latency tuning, provider experiments, persona builder UI, desktop wrapper.

## 10. Non-functional requirements

- No API keys in the client; all provider calls go through the server.
- Graceful degradation: if TTS fails, fall back to text; if memory retrieval fails, continue without it.
- Session cost visible in a debug panel.
- Deleting a memory removes it from retrieval immediately.
- Proactive messaging (Phase 4) must be capped, rate-limited and easy to mute.

### Budget and cost control

- Every port call logs input and output tokens, STT and TTS audio seconds, and the computed cost; prices live in one config file.
- Session and daily totals show in a debug panel.
- A configurable daily cap stops provider calls and shows a message when it is reached.
- Set a spending limit or alert on the provider's own console too, to catch runaway loops.
- Automated tests use fake adapters; only deliberate manual runs spend money.

### ASSETS.md starter

No asset is added to the repo without a row here.

```markdown
# Assets

| Asset | File | Source | License / terms | Notes |
|---|---|---|---|---|
| Vanya avatar | assets/vanya.vrm | Created by me in VRoid Studio | Own creation; check VRoid Studio's terms for any preset hair, clothes or textures used | Expression set: see docs/avatar-audit.md |
| Idle/gesture clips | assets/anim/*.vrma | (fill in per file) | (fill in per file) | |
```

## 11. Open items to settle before Phase 1

- Settled: the VRM model (made in VRoid Studio), the monorepo layout, the micro-architecture, Hinglish as the language, the address style ("tu" with deliberate "aap"), and the 12 voice samples.
- Avatar expression audit (Phase 1): list which expressions the model actually has. VRoid models usually have joy, sorrow, angry, fun, the five mouth shapes and blink, but no built-in surprised or curious, so those need approximations.
- Name or nickname Vanya uses for the user: not chosen yet.
- Whether Gemini TTS handles Hinglish well enough: decided by the Phase 2 test and evaluation spike.
- License check for any VRoid preset items or textures used in the model.

## 12. Instructions for the coding agent

- Build one phase at a time; do not start the next until acceptance checks pass.
- Keep every provider behind its interface; never call a vendor SDK from the orchestrator directly.
- Write the acceptance test for a feature before or alongside the feature.
- Check current official docs for any external API before using it, since models and SDKs change.
- Commit at the end of each phase with a short report: what works, what was verified, known gaps.
