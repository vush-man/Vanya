# Vanya

Vanya is a voice-first 3D companion. Phase 0 provides a local turn console and a fully scripted server. The debug page connects to the same WebSocket that later avatar and voice modules will consume.

## Run locally

From the repository root, install the server dependencies, GNU Make, Node.js and pnpm into the named Conda environment `vanya`. Run the setup command again to update an existing environment.

```sh
conda env update --name vanya --file environment.yml
conda activate vanya
make dev
```

Open http://127.0.0.1:8000. Send **/demo** to see all seven event types, including a simulated synthesis failure and recovery. Send ordinary text for a successful turn. The client has no build dependencies. Its pnpm dev script starts FastAPI with the active environment’s Python and serves both the page and WebSocket at one origin. In a shell without activation, use `conda run --no-capture-output --name vanya make dev`.

Copy `.env.example` to `.env` to override the server's daily cap or metrics database. All costs are simulated USD. Each WebSocket connection starts a session. Daily totals survive restarts in SQLite. The demo uses one server worker.

## Verify

```sh
make generate
make test
# With make dev running and playwright-cli + Chrome installed:
make browser
```

The generator reads `protocol/v1.json` and produces JSON Schema, Python protocols and TypedDicts, and TypeScript declarations. Contract suites enumerate the adapter registry. The browser check calls `window.__vanya.sendText("/demo")`, reads the rendered event log, and checks idle state and cost. Evidence screenshots stay local. For development, the same checks on the core can run with `python -m unittest discover -s contract-tests -v`.

## Interfaces

Send `{"text":"Hello"}` or `{"audio":"<base64 PCM WAV>"}` to `/ws/v1`. Each response includes `version`, `turn_id`, and `type`. The last event of an accepted turn is `turn_end`. The browser exposes `sendText(text)`, `getState()`, and `getMetrics()` on `window.__vanya`.

Choose adapters and stage order in `server/config.yaml`. Edit simulated per-unit rates in `server/prices.json`. See [decisions](docs/decisions.md), the [asset record](assets/ASSETS.md), and the [Phase 0 report](docs/phase0-report.md).
