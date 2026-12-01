# Phase 1 acceptance report

Phase 1 implements local avatar rendering and text chat. A user can orbit Vanya, send text, see her expression change and receive replies in short bubbles. The debug panel shows connection state, activity, emotion, turn latency and USD totals.

## Verification

| Check | Result |
|---|---|
| Backend | `conda run --no-capture-output -n vanya make test` passed all 18 tests, including every adapter contract. The Gemini contract uses a recorded response shape. |
| Persona and parser | Verified all 12 examples against the spec, including the user-approved “Itni” correction. Tests exercised every split position in a tagged reply, repeated punctuation, nested, oversized and unclosed tags, speech spelling, and sentence indices. |
| Budget and history | Tests covered admission before provider invocation, concurrent reservations on separate SQLite connections, settlement at actual rates, cached tokens, restart and UTC day boundaries. A second turn saw the first exchange. Another session started empty. |
| Avatar | Chrome loaded the actual local VRM through FastAPI using the pinned Three.js and three-vrm packages. Playwright called `setEmotion` for happy, sad and surprised and captured distinct facial expressions. A twenty-frame idle sequence captured changes in the face, head and torso. Dragging the canvas changed the view. |
| Text UI | Playwright used both `sendText` and the visible composer. The scripted turn rendered two bubbles separated by the typing pause, kept normalized speech out of the UI and returned to idle. A simulated missing VRM displayed the local path hint and left the send control available. |
| Design | Checked desktop and mobile with the same renderer, protocol and debug API. No horizontal overflow at 320, 390, 768, 1024 or 1440 px. The successful mobile chat run had zero browser console errors. UI copy lint returned zero failures and warnings. |
| Commits | Features landed in `26adf0f`. The final UI landed in `4106118`; this second commit also contains the user’s sample capitalization edit. |

## Manual Gemini conversation

The user ran `python -m server.manual_gemini` in the native `vanya` environment. The first prompt named a fictional plant Orbit. Gemini greeted it, then recalled its name on the second turn. The server logged both receipts with status `ok`; both were independently checked in SQLite. The model was `gemini-3.1-flash-lite`. The costs below apply Google’s standard paid text rates to the reported usage.

| Turn | Input tokens | Output including thinking | Cached input | USD |
|---|---:|---:|---:|---:|
| Greeting | 640 | 36 | 0 | 0.000214 |
| Recall | 678 | 31 | 0 | 0.000216 |
| **Total** | **1,318** | **67** | **0** | **0.000430** |

The native conversation used the production session handler and real adapter. Browser acceptance used the same handler with the deterministic fake. The browser screenshots therefore show scripted messages.

## Local evidence

The screenshots, frame sequence and VRM are excluded from Git. On the verification machine, open [desktop chat](evidence/phase1/chat.png), [mobile chat](evidence/phase1/mobile.png), [happy](evidence/phase1/happy.png), [sad](evidence/phase1/sad.png), [surprised](evidence/phase1/surprised.png), [orbit](evidence/phase1/orbit.png) or [idle animation](evidence/phase1/idle.gif). The GIF plays the sampled frames at 220 ms each. The original twenty PNGs are beside it.

For a repeatable browser run, start the server with `VANYA_LLM=fake`, then use `make browser` and `make avatar-test`. The latter requires the local VRM. For headless Chrome on this machine, playwright-cli used the Chrome channel with `--use-gl=angle`, `--use-angle=swiftshader`, `--enable-unsafe-swiftshader` and `--in-process-gpu`. The constrained test host also required `--single-process` and `--no-sandbox`.

## Decisions and gaps

- The model has a native surprised preset and all five mouth shapes. Curious and tease use recipes combining native expressions and posture. See [avatar audit](avatar-audit.md) and [foundation and phase decisions](decisions.md).
- The $0.30 default daily cap reserves the full permitted input plus 256 output tokens. A call needs $0.262528 available even for a short message. Actual usage replaces the reservation after a successful call. A connection loss after dispatch can leave an unresolved reservation until the UTC day rolls over.
- An earlier sandbox attempt produced zero reported tokens and a historical `unconfirmed_upper_bound` diagnostic row of $0.262528. This row is separate from the two confirmed receipts above. The final implementation holds uncertain usage in reservations and records the call as `awaiting_usage`.
- The additional debug method `speak(text)` returns false. Audio playback and persisted conversation history remain assigned to their later phases. The idle sequence demonstrates the combined rig; individual layers were not benchmarked in isolation.
- Recommended spec clarifications: distinguish confirmed spend from outstanding reservations in the debug panel; specify whether a future token-count preflight should reduce the minimum headroom for a short turn; retain a synthetic live conversation alongside offline browser acceptance so real-provider spending stays deliberate.
