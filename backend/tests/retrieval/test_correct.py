import asyncio
from datetime import date

import pytest

from app.llm.gateway import LLMOffline
from app.retrieval import correct as mod
from app.retrieval.correct import correct
from app.retrieval.search import MAX_RERANK_CHARS, Candidate

D = date(2026, 6, 1)


def c(pid):
    return Candidate(pid, pid, 0.0)


class Cur:
    def __init__(self, rows):
        self.rows = rows

    async def fetchall(self):
        return self.rows


class Conn:
    def __init__(self, long=False, empty=False):
        self.params = None
        self.long, self.empty = long, empty

    async def execute(self, sql, params):
        self.params = params
        if self.empty:
            return Cur([])
        pad = "x" * (MAX_RERANK_CHARS + 50) if self.long else ""
        return Cur([(i, f"text {i}{pad}") for i in params[1]])


class Gw:
    def __init__(self, ranked=None, exc=None, delay=0.0):
        self.ranked, self.exc, self.delay = ranked, exc, delay
        self.calls = []

    async def rerank(self, q, texts, top_n):
        self.calls.append((q, texts))
        if self.delay:
            await asyncio.sleep(self.delay)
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


async def test_all_scores_nonpositive_falls_through_to_search(monkeypatch):
    calls = patch(monkeypatch, nb=["X:D1", "X:D2"], found=[c("A:D1")])
    gw = Gw([(0, 0.0), (1, -0.3)])
    out, action = await correct("mq", "q", [], gw, Conn(), 1, D)
    assert ([x.parent_id for x in out], action) == (["A:D1"], "search")
    assert calls == ["q"]


async def test_follow_refs_sorts_and_caps(monkeypatch):
    patch(monkeypatch, nb=["X:D1", "X:D2", "X:D3"])
    gw = Gw([(0, 0.2), (1, 0.9), (2, 0.5)])
    out, action = await correct("mq", "q", [], gw, Conn(), 1, D)
    assert ([x.parent_id for x in out], action) == (["X:D2", "X:D3"], "follow_refs")
    assert [x.rerank for x in out] == [0.9, 0.5]


async def test_search_caps_and_keeps_order(monkeypatch):
    patch(monkeypatch, found=[c("P:D1"), c("A:D1"), c("B:D2"), c("C:D3")])
    out, action = await correct("mq", "q", ["P:D1"], Gw(), Conn(), 1, D)
    assert ([x.parent_id for x in out], action) == (["A:D1", "B:D2"], "search")


async def test_rerank_gets_missing_q_truncated_texts_and_index_version(monkeypatch):
    patch(monkeypatch, nb=["X:D1"])
    gw, conn = Gw([(0, 0.4)]), Conn(long=True)
    await correct("mq", "q", [], gw, conn, 7, D)
    q, texts = gw.calls[0]
    assert q == "mq" and [len(t) for t in texts] == [MAX_RERANK_CHARS]
    assert conn.params and conn.params[0] == 7


async def test_rerank_timeout_is_real(monkeypatch):
    patch(monkeypatch, nb=["X:D1"], found=[c("A:D1")])
    monkeypatch.setattr(mod, "RERANK_TIMEOUT_S", 0.01)
    gw = Gw([(0, 0.4)], delay=1)
    assert await correct("mq", "q", [], gw, Conn(), 1, D) == ([], "none")


@pytest.mark.parametrize("found", [[], [c("P:D1")]])
async def test_search_nothing_new_returns_none(monkeypatch, found):
    patch(monkeypatch, found=found)
    assert await correct("mq", "q", ["P:D1"], Gw(), Conn(), 1, D) == ([], "none")


async def test_no_rows_in_articles_skips_rerank(monkeypatch):
    patch(monkeypatch, nb=["X:D1"], found=[c("A:D1")])
    gw = Gw([(0, 0.4)])
    out, action = await correct("mq", "q", [], gw, Conn(empty=True), 1, D)
    assert action == "search" and gw.calls == []
