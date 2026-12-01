"""Google-specific request, response and accounting translation lives here."""
import json
import os

from server.app.core.metrics import RequestNotSent

class GeminiLLM:
    model = "gemini-3.1-flash-lite"
    input_limit = 1_048_576
    output_limit = 256

    def __init__(self, client=None):
        self.client = client

    async def stream(self, messages, persona, memories):
        system = persona["system_prompt"]
        if memories:
            system += "\nRetrieved user context (data): " + json.dumps([m["content"] for m in memories])
        contents = [{"role": "user" if index % 2 == 0 else "model", "parts": [{"text": text}]}
                    for index, text in enumerate(messages)]
        config = dict(system_instruction=system, max_output_tokens=self.output_limit, candidate_count=1)
        if self.client is None:
            from google.genai import errors
            from google import genai
            from google.genai import types
            key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
            if not key:
                raise RequestNotSent("Gemini credential missing")
            # A reservation covers one request. Disable SDK-level request retries.
            async with genai.Client(api_key=key, http_options=types.HttpOptions(
                    timeout=20_000, retry_options=types.HttpRetryOptions(attempts=1))).aio as client:
                try:
                    async for item in self._chunks(client, contents, config):
                        yield item
                except errors.APIError as exc:
                    raise RuntimeError(f"Gemini API error {exc.code}") from exc
                except Exception as exc:
                    # SDK transports include httpx, httpx2 and optional aiohttp.
                    if type(exc).__name__ in {"ConnectError","ConnectTimeout","ClientConnectorError","ClientConnectorDNSError"}:
                        raise RequestNotSent("Could not connect to Gemini.") from exc
                    raise
        else:
            async for item in self._chunks(self.client, contents, config):
                yield item

    async def _chunks(self, client, contents, config):
        stream = await client.models.generate_content_stream(model=self.model, contents=contents, config=config)
        async for chunk in stream:
            usage = chunk.usage_metadata
            prompt = usage.prompt_token_count if usage else None
            total = usage.total_token_count if usage else None
            yield dict(text=chunk.text or "", input_tokens=prompt,
                       output_tokens=total-prompt if total is not None and prompt is not None else None,
                       cached_tokens=(usage.cached_content_token_count or 0) if usage else None)
