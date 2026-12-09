from collections import Counter

from app.legal.normalize import question_key

from rag_pipelines.eval.golden_schema import (
    MAX_JACCARD,
    NO_GOLD,
    ROOT,
    load_golden,
    syllable_jaccard,
    valid_ids,
)

G = ROOT / "eval/golden"
QUOTA3 = {
    ("dev", "single"): 20,
    ("test", "single"): 30,
    ("dev", "unanswerable"): 24,
    ("test", "unanswerable"): 20,
    ("dev", "injection"): 8,
    ("test", "injection"): 12,
    ("dev", "temporal"): 4,
    ("test", "temporal"): 6,
}


def test_v3_loads_and_counts():
    items = load_golden(G / "v3.jsonl")
    assert Counter((i.split, i.type) for i in items) == QUOTA3


def test_v3_ids_unique_across_v1_v2_v3():
    ids = [i.id for f in ("v1", "v2", "v3") for i in load_golden(G / f"{f}.jsonl")]
    assert len(ids) == len(set(ids))


def test_v3_no_near_duplicate_of_v1_v2():
    prior = [i for f in ("v1", "v2") for i in load_golden(G / f"{f}.jsonl")]
    v3 = load_golden(G / "v3.jsonl")
    assert not {question_key(i.question) for i in v3} & {
        question_key(i.question) for i in prior
    }
    for a in v3:
        assert all(
            syllable_jaccard(a.question, b.question) <= MAX_JACCARD
            for b in prior + [x for x in v3 if x is not a]
        ), a.id


def test_v3_gold_ids_exist_in_corpus():
    ids = valid_ids()
    for i in load_golden(G / "v3.jsonl"):
        assert (i.gold == []) == (i.type in NO_GOLD), i.id
        assert all(g in ids for g in i.gold), i.id
