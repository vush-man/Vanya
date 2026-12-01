# Vanya

Vanya is a voice-first 3D companion. Phase 1 renders the local VRM, animates expressions and streams text into short chat bubbles.

## Run locally

From the repository root, install the server dependencies, GNU Make, Node.js and pnpm into the named Conda environment `vanya`. Run the setup command again to update an existing environment.

```sh
conda env update --name vanya --file environment.yml
conda activate vanya
pnpm --dir client install --frozen-lockfile
make dev
```

If PowerShell reports that `make` is unrecognized after activation, launch directly from the installed environment:

```powershell
conda run --no-capture-output -n vanya make dev
```

Open http://127.0.0.1:8000. Drag to orbit or scroll to zoom. Set the server-side `VANYA_AVATAR_PATH` if your model is outside `assets/vanya.vrm`. The UI displays an explanation if the local file is missing.

Copy `.env.example` to `.env` and set `GEMINI_API_KEY` for live chat. The default `VANYA_LLM=auto` selects Gemini when that key is configured. Use `VANYA_LLM=fake` for deterministic tests, then send **/demo** to exercise all seven events. Restart the server after changing configuration. The named environment and the local pnpm installation serve the app without a CDN.

The default cap is $0.30 per UTC day. Existing local overrides still apply. Paid calls reserve $0.262528 each, then settle against provider usage. Session history lives in the WebSocket connection. The SQLite ledger stores usage without message text. Run `conda run --no-capture-output -n vanya python -m server.manual_gemini` for the deliberate two-turn paid smoke test.

## Verify

```sh
make generate
make test
# With make dev running and playwright-cli + Chrome installed:
make browser
# With the local VRM and WebGL enabled:
make avatar-test
```

The generator reads `protocol/v1.json` and produces JSON Schema, Python protocols and TypedDicts, and TypeScript declarations. Contract suites enumerate the adapter registry. The browser check calls `window.__vanya.sendText("/demo")`, reads the rendered event log, and checks idle state and cost. Evidence screenshots stay local. For development, the same checks on the core can run with `python -m unittest discover -s contract-tests -v`.

## Interfaces

Send `{"text":"Hello"}` or `{"audio":"<base64 PCM WAV>"}` to `/ws/v1`. Each response includes `version`, `turn_id`, and `type`. The last event of an accepted turn is `turn_end`. The browser exposes `sendText(text)`, `setEmotion(tag)`, `speak(text)` (Phase 2 stub), `getState()`, and `getMetrics()` on `window.__vanya`.

Choose adapters and stage order in `server/config.yaml`. Edit simulated per-unit rates in `server/prices.json`. See [decisions](docs/decisions.md), the [asset record](assets/ASSETS.md), and the [Phase 0 report](docs/phase0-report.md).
