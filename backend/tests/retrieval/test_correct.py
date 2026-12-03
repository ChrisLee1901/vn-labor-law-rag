from datetime import date

import pytest

from app.llm.gateway import LLMOffline
from app.retrieval import correct as mod
from app.retrieval.correct import correct
from app.retrieval.search import Candidate

D = date(2026, 6, 1)


def c(pid):
    return Candidate(pid, pid, 0.0)


class Cur:
    def __init__(self, rows):
        self.rows = rows

    async def fetchall(self):
        return self.rows


class Conn:
    async def execute(self, sql, params):
        return Cur([(i, f"text {i}") for i in params[1]])


class Gw:
    def __init__(self, ranked=None, exc=None):
        self.ranked, self.exc = ranked, exc

    async def rerank(self, q, texts, top_n):
        if self.exc:
            raise self.exc
        return self.ranked


def patch(monkeypatch, nb=(), found=None, search_exc=None):
    calls = []

    async def ref(*a):
        return list(nb)

    async def ret(q, *a, **k):
        calls.append(q)
        if search_exc:
            raise search_exc
        return found

    monkeypatch.setattr(mod, "ref_neighbors", ref)
    monkeypatch.setattr(mod, "retrieve", ret)
    return calls


async def test_follow_refs_keeps_positive_scores(monkeypatch):
    patch(monkeypatch, nb=["X:D1", "X:D2"])
    gw = Gw([(0, 0.4), (1, 0.0)])
    out, action = await correct("mq", "q", ["P:D1"], gw, Conn(), 1, D)
    assert ([x.parent_id for x in out], action) == (["X:D1"], "follow_refs")


async def test_falls_back_to_search_without_neighbors(monkeypatch):
    calls = patch(monkeypatch, found=[c("BLLD:D35"), c("A:D1"), c("B:D2")])
    out, action = await correct("mq", "q", ["BLLD:D35"], Gw(), Conn(), 1, D)
    assert ([x.parent_id for x in out], action) == (["A:D1", "B:D2"], "search")
    assert calls == ["q"]


async def test_uses_missing_q_when_query_none(monkeypatch):
    calls = patch(monkeypatch, found=[c("A:D1")])
    await correct("mq", None, [], Gw(), Conn(), 1, D)
    assert calls == ["mq"]


@pytest.mark.parametrize("exc", [LLMOffline("x"), TimeoutError()])
async def test_failures_return_none_action(monkeypatch, exc):
    patch(monkeypatch, nb=["X:D1"])
    assert await correct("mq", "q", [], Gw(exc=exc), Conn(), 1, D) == ([], "none")
    patch(monkeypatch, search_exc=exc)
    assert await correct("mq", "q", [], Gw(), Conn(), 1, D) == ([], "none")
