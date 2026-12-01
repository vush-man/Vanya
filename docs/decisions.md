# Foundation decisions

- The supplied document was named “Vanya — Revised Spec & Build Plan.md”. Its contents are preserved at the requested canonical path, `docs/spec.md`.
- The development server serves the buildless client and WebSocket from one loopback origin. The pnpm script launches uv. The root npm files and installed vgpu dependency predate Phase 0 and are independent of the console.
- Contract v1 uses a small JSON interface description. Its generator and the core contract tests run with the Python standard library. Output events are discriminated by type and carry a turn ID and version.
- Phase 0 deltas contain one complete sentence with its display and speech spellings. Zero-based indices associate affect and audio with a sentence. The fake maps four spec spellings and emits standalone base64 WAVs. Playback, capture, avatar rendering, the full persona package and the additional avatar debug methods belong to later phases.
- The fake's ordinary reply succeeds. The reserved input `/demo` adds a sentence for which synthesis deliberately fails. This exercises error recovery and all seven wire events in one turn.
- Metering uses deterministic whitespace token estimates, decoded WAV duration, synthetic rates, and UTC calendar days. SQLite persists the fake metrics sink. Every capability port is measured. The sink is the terminal accounting operation to avoid recursive self-measurement. One process accounts for open streams when admitting new calls. An already admitted call may finish above the cap. Production reservations and provider-reported usage belong with the first paid adapter.
- Each connection owns one session and processes turns serially. The in-memory fake memory store implements user-scoped CRUD. Full memory records, extraction, retrieval scoring, and persistence are Phase 3.
- The VRM's embedded terms disable redistribution. The supplied file was moved to `assets/vanya.vrm` and excluded from Git. Its author and metadata are transcribed in `assets/ASSETS.md`. Asset provenance for preset components remains open.
- Browser evidence stays local under `docs/evidence/phase0/` to honor the screenshot rule.
