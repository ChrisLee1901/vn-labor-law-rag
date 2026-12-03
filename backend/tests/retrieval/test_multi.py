from datetime import date

from app.retrieval import multi
from app.retrieval.multi import merge_slots, retrieve_many, rrf_merge
from app.retrieval.search import Candidate

D1, D2, D3 = date(2026, 1, 1), date(2027, 1, 1), date(2028, 1, 1)


def c(pid):
    return Candidate(pid, pid, 0.0)


def ids(xs):
    return [x.parent_id for x in xs]


def test_merge_slots_reserves_one_per_list():
    a = [c("A1"), c("A2"), c("A3"), c("A4"), c("A5"), c("A6")]
    assert ids(merge_slots([a, [c("B1"), c("A1")]]))[:2] == ["A1", "B1"]
    assert len(merge_slots([a, [c("B1")]])) == 6


def test_rrf_merge_prefers_agreement_and_dedupes():
    assert ids(rrf_merge([[c("X"), c("Y")], [c("Y"), c("Z")]])) == ["Y", "X", "Z"]


async def test_retrieve_many_caps_and_orders(monkeypatch):
    calls = []

    async def fake(q, d, *a, **k):
        calls.append((q, d))
        return [c(f"{q}{d.year}")]

    monkeypatch.setattr(multi, "retrieve", fake)
    out = await retrieve_many(["q1", "q2", "q3"], [D1, D2, D3], None, None, 1, True)
    assert len(calls) == 6 and len(out) == 6
    assert ids(out[0]) == ["q12026"] and ids(out[3]) == ["q22026"]
