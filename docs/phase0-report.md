# Phase 0 report

**Status:** Foundation implemented. The first commit exists. Full development-command acceptance remains open.

## Working foundation

The FastAPI entry point serves a same-origin client and a versioned WebSocket. Config selects six fake capability adapters, the metrics sink, and the ordered async pipeline stages. The debug console exposes the three requested browser methods. The fake audio path runs turn detection and STT before joining the typed path. The local ledger records per-call latency, tokens, audio duration, status and simulated cost.

## Verification

| Check | Method | Result |
|---|---|---|
| Adapter contracts | Python unittest discovery in `contract-tests/` | Seven suites exercised every registered fake, including the metrics sink. |
| Pipeline | Typed `/demo` and fixed WAV turns | All seven event types, common turn ID, aligned speech text, graceful synthesis failure, terminal cost and timing. |
| Budget | Low cap, reopen the ledger, advance the UTC day | Further provider invocation blocked, blocked call incurs zero cost, daily total resets. |
| Browser | playwright-cli with installed Chrome, loopback HTTP and WebSocket, `window.__vanya.sendText("/demo")` | All seven event types visible, debug state returns to idle, positive session cost, daily total includes the session. Local screenshot in `docs/evidence/phase0/fake-turn.png`. |
| Protocol and syntax | Regenerate artifacts, compile Python, check client JavaScript | Passed. |
| Normal launch | `make dev` | Pending. The named Conda environment `vanya` runs Python 3.12.16 and passed all ten core tests. Installing the runtime dependencies, Make and pnpm is blocked in this workspace. |
| First commit | Stage the Phase 0 paths | Verified existing commit `e584c7f` in the current checkout. |

The browser ran the production session handler, pipeline, adapters and client over a temporary server using the locally cached websockets package. This verifies the network exchange and visible result. FastAPI routing and the Make/pnpm launch still require verification after the Conda environment is provisioned.

## Decisions and recommended spec clarifications

See [foundation decisions](decisions.md) for the canonical spec filename, fake pricing, UTC budget semantics, sentence granularity, and the local-only VRM. Specify the expected error fixture in the Phase 0 acceptance criteria and state whether future paid calls must reserve a worst-case charge before admission. The embedded model author is pixiv VRoid Project and redistribution is disabled. Preserve that distinction in future asset documentation. Phase 1 has not started.
