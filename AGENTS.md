# Vanya working rules

Follow the repository rules in [.tessl/RULES.md](.tessl/RULES.md) and the shared ../.tessl/RULES.md when present. Read docs/spec.md before implementation. Work one phase at a time and record ambiguous choices in docs/decisions.md.

- Define a versioned port only when a second implementation is plausible. Write the fake first and run its contract suite against every adapter.
- Keep vendor SDKs inside server adapters. Route all provider calls through the server and keep API keys out of the client.
- Check current official documentation before using an external API or SDK.
- Never commit screenshots, chat exports or personal reference material.
- Write acceptance tests alongside features. Verify the client with playwright-cli and keep screenshots locally under docs/evidence/phaseN/.
- Finish each phase with its report and commit.
