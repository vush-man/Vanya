from uuid import uuid4

class FakeMemory:
    def __init__(self):
        self.rows = {}

    async def add(self, user_id, content):
        row = dict(user_id=user_id, id=uuid4().hex, content=content)
        self.rows[user_id, row["id"]] = row
        return row.copy()

    async def list(self, user_id):
        return [row.copy() for (owner, _), row in self.rows.items() if owner == user_id]

    async def search(self, user_id, query):
        return [row for row in await self.list(user_id) if query.casefold() in row["content"].casefold()]

    async def update(self, user_id, id, content):
        row = self.rows[user_id, id]
        row["content"] = content
        return row.copy()

    async def delete(self, user_id, id):
        self.rows.pop((user_id, id), None)
