async def tags(stream, ctx):
    """Bounded cross-chunk scanner. Nested groups are malformed and discarded whole."""
    depth = 0
    name = ""
    invalid = False
    async for item in stream:
        if "token" not in item:
            yield item
            continue
        chars = []
        for char in item["token"]:
            if char == "[":
                if chars:
                    yield {"fragment": "".join(chars)}
                    chars.clear()
                invalid = depth > 0
                depth += 1
                name = ""
            elif char == "]":
                if depth == 0:
                    continue
                depth -= 1
                if depth or invalid:
                    continue
                if name in ctx.allowed_tags:
                    yield dict(type="emotion", tag=name, intensity=0.9)
                elif name == "break":
                    yield dict(type="message_break")
                elif name in {"gesture:nod","gesture:wave","gesture:shrug","gesture:think"}:
                    yield dict(type="gesture", name=name.split(":")[1])
            elif depth:
                if len(name) < 48:
                    name += char
                else:
                    invalid = True
                if char == "\n":
                    depth = 0
                    chars.append(" ")
            else:
                chars.append(char)
        if chars:
            yield {"fragment": "".join(chars)}
