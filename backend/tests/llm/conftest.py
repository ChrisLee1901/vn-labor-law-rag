import asyncio

import pytest


class _FakeGW:
    def __init__(self, reply=None, raise_=None, sleep=0.0):
        self.reply, self.raise_, self.sleep, self.calls = reply, raise_, sleep, []

    async def chat_json(self, messages, schema, max_tokens=256):
        self.calls.append(messages)
        if self.sleep:
            await asyncio.sleep(self.sleep)
        if self.raise_:
            raise self.raise_
        return self.reply


@pytest.fixture
def FakeGW():
    return _FakeGW
