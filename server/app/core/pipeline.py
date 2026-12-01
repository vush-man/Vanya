async def single(item):
    yield item

def run(stages, item, context):
    stream = single(item)
    for stage in stages:
        stream = stage(stream, context)
    return stream
