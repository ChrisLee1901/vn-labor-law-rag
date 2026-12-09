"""Chọn 120 câu golden từ ứng viên + kết quả kiểm chéo.
Chạy: python -m rag_pipelines.eval.select_golden --candidates ... --verification ... --out eval/golden/v1.jsonl --sample eval/golden/review_sample.csv"""

import argparse
import csv
import json
import random
import sys
import unicodedata
from collections import Counter, defaultdict
from dataclasses import asdict
from pathlib import Path

from rag_pipelines.eval.golden_schema import (
    MAX_JACCARD,
    NO_GOLD,
    QUOTA,
    ROOT,
    TYPES,
    GoldItem,
    syllable_jaccard,
    valid_ids,
    validate_set,
)

SEED = 42
NL = "\n"
WORK = ROOT / "eval/golden/_work"


def _jsonl(path) -> list[dict]:
    return [
        json.loads(ln)
        for ln in Path(path).read_text(encoding="utf-8").splitlines()
        if ln.strip()
    ]


def _nfc(c: dict) -> dict:
    nfc = lambda s: unicodedata.normalize("NFC", s).strip()  # noqa: E731
    return {
        **c,
        **{k: nfc(c[k]) for k in ("question", "answer", "source_quote")},
        "gold": [nfc(g) for g in c["gold"]],
    }


def _reject(c: dict, v: dict | None, ids) -> str | None:
    """Lý do loại ứng viên (None = giữ)."""
    if v is None:
        return "no_verification"
    if c["type"] in NO_GOLD:
        return "answerable_but_should_not" if v["answerable"] else None
    if not v["answerable"]:
        return "not_answerable"
    if not c["gold"] or not all(g in ids for g in c["gold"]):
        return "invalid_gold"
    if not set(c["gold"]) & set(v["gold"]):
        return "no_gold_overlap"
    return None


def select(
    cands: list[dict], verif: list[dict], ids
) -> tuple[list[GoldItem], dict, dict]:
    """=> (items, thống kê loại theo type, thiếu theo type)."""
    ver = {v["cand_index"]: v for v in verif}
    cands = [_nfc(c) for c in cands]
    seen: set[str] = set()
    stats: dict[str, Counter] = {t: Counter() for t in TYPES}
    kept: dict[str, list[dict]] = defaultdict(list)
    for i, c in enumerate(cands):
        s = stats[c["type"]]
        s["total"] += 1
        why = _reject(c, ver.get(i), ids) or (
            "copy"
            if syllable_jaccard(c["question"], c["source_quote"]) > MAX_JACCARD
            else None
        )
        if not why and c["question"] in seen:
            why = "duplicate"
        if not why:
            seen.add(c["question"])
        if why:
            s[why] += 1
        else:
            s["kept"] += 1
            kept[c["type"]].append(
                {**c, "gold": [] if c["type"] in NO_GOLD else c["gold"]}
            )
    short = {t: QUOTA[t] - len(kept[t]) for t in TYPES if len(kept[t]) < QUOTA[t]}
    rng = random.Random(SEED)
    chosen = []
    for t in TYPES:
        pick = kept[t][: QUOTA[t]]  # ưu tiên ứng viên đứng trước
        order = list(range(len(pick)))
        rng.shuffle(order)
        dev = set(order[: len(pick) // 3])
        chosen += [(c, "dev" if j in dev else "test") for j, c in enumerate(pick)]
    rng.shuffle(chosen)
    items = [
        GoldItem(
            f"q{n:03d}",
            c["question"],
            c["answer"],
            c["gold"],
            c["type"],
            c["as_of"],
            sp,
            c["source_quote"],
        )
        for n, (c, sp) in enumerate(chosen, 1)
    ]
    return items, {t: dict(s) for t, s in stats.items()}, short


def _dieu(g: str) -> str:
    return ":".join(g.split(":")[:2])


def select_lot(cands, verif, ids, quotas, prior, prefix="s"):
    """Lô mới (v3): quota (dev, test) theo type, id `<prefix>NNN`, bỏ gần-trùng prior, tối đa 2 câu/Điều.
    => (items, thống kê loại, thiếu, subtype theo id)."""
    ver = {v["cand_index"]: v for v in verif}
    cands = [_nfc(c) for c in cands]
    stats: dict[str, Counter] = defaultdict(Counter)
    pool: dict[str, dict[str | None, list[dict]]] = defaultdict(
        lambda: defaultdict(list)
    )
    seen = [i.question for i in prior]
    for i, c in enumerate(cands):
        t = c["type"]
        if t not in quotas:
            continue
        stats[t]["total"] += 1
        why = _reject(c, ver.get(i), ids)
        if not why and syllable_jaccard(c["question"], c["source_quote"]) > MAX_JACCARD:
            why = "copy"
        if not why and any(
            syllable_jaccard(c["question"], q) > MAX_JACCARD for q in seen
        ):
            why = "near_duplicate"
        if why:
            stats[t][why] += 1
        else:
            pool[t][c.get("subtype")].append(c)
    per_dieu = Counter(_dieu(g) for i in prior for g in set(map(_dieu, i.gold)))
    chosen_q: list[str] = []
    rng = random.Random(SEED)
    chosen, short = [], {}
    for t, (nd, nt) in quotas.items():
        n = nd + nt
        groups = [
            list(g) for _, g in sorted(pool[t].items(), key=lambda kv: str(kv[0]))
        ]
        pick = []
        while len(pick) < n and any(groups):  # vòng tròn qua subtype để cân bằng
            for g in groups:
                while g and len(pick) < n:
                    c = g.pop(0)
                    gold = {_dieu(x) for x in c["gold"]}
                    near = any(
                        syllable_jaccard(c["question"], q) > MAX_JACCARD
                        for q in chosen_q
                    )
                    if near or any(per_dieu[d] >= 2 for d in gold):
                        stats[t]["near_duplicate" if near else "dieu_cap"] += 1
                        continue
                    per_dieu.update(gold)
                    chosen_q.append(c["question"])
                    pick.append(c)
                    break
        if len(pick) < n:
            short[t] = n - len(pick)
        d = 0
        for j, c in enumerate(pick):  # chia dev/test đều theo thứ tự vòng tròn
            to_dev = d < nd and d * len(pick) <= j * nd
            d += to_dev
            chosen.append((c, "dev" if to_dev else "test"))
        stats[t]["kept"] = len(pick)
    rng.shuffle(chosen)
    items, sub = [], {}
    for n, (c, sp) in enumerate(chosen, 1):
        it = GoldItem(
            f"{prefix}{n:03d}",
            c["question"],
            c["answer"],
            c["gold"] if c["type"] not in NO_GOLD else [],
            c["type"],
            c["as_of"],
            sp,
            c["source_quote"],
        )
        items.append(it)
        if c.get("subtype"):
            sub[it.id] = c["subtype"]
    return items, {t: dict(s) for t, s in stats.items()}, short, sub


def main(argv=None, ids=None) -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--candidates", type=Path, default=WORK / "candidates.jsonl")
    ap.add_argument("--verification", type=Path, default=WORK / "verification.jsonl")
    ap.add_argument("--out", type=Path, default=ROOT / "eval/golden/v1.jsonl")
    ap.add_argument(
        "--sample", type=Path, default=ROOT / "eval/golden/review_sample.csv"
    )
    ap.add_argument("--stats", type=Path, default=WORK / "select_stats.json")
    ap.add_argument("--prefix", help="chế độ lô mới: id <prefix>NNN, bỏ validate_set")
    ap.add_argument("--prior", type=Path, nargs="*", default=[])
    ap.add_argument("--quota", nargs="*", default=[], help="type=dev,test")
    a = ap.parse_args(argv)
    if a.prefix:
        return _main_lot(a, ids)
    items, stats, short = select(
        _jsonl(a.candidates),
        _jsonl(a.verification),
        valid_ids() if ids is None else ids,
    )
    a.stats.parent.mkdir(parents=True, exist_ok=True)
    a.stats.write_text(
        json.dumps({"stats": stats, "shortfall": short}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    for t, s in stats.items():
        print(f"{t}: {s}")
    if short:
        print(f"SHORTFALL (need more kept candidates): {short}", file=sys.stderr)
        return 1
    if errs := validate_set(items, valid_ids() if ids is None else ids):
        print("INVALID SET, not written:", *errs, sep="\n", file=sys.stderr)
        return 1
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(
        "".join(json.dumps(asdict(i), ensure_ascii=False) + "\n" for i in items),
        encoding="utf-8",
    )
    with a.sample.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["id", "type", "question", "answer", "gold", "ok"])
        w.writerows(
            [i.id, i.type, i.question, i.answer, ";".join(i.gold), ""]
            for i in random.Random(SEED).sample(items, 20)
        )
    print(f"wrote {len(items)} items -> {a.out}")
    return 0


def _main_lot(a, ids) -> int:
    from rag_pipelines.eval.golden_schema import load_golden

    quotas = {
        k: tuple(map(int, v.split(",")))
        for k, v in map(lambda x: x.split("="), a.quota)
    }
    prior = [i for p in a.prior for i in load_golden(p)]
    items, stats, short, sub = select_lot(
        _jsonl(a.candidates),
        _jsonl(a.verification),
        valid_ids() if ids is None else ids,
        quotas,
        prior,
        a.prefix,
    )
    for t, s in stats.items():
        print(f"{t}: {s}")
    if short:
        print(f"SHORTFALL: {short}", file=sys.stderr)
        return 1
    cnt = Counter((i.type, i.split) for i in items)
    print("counts:", {f"{t}/{s}": n for (t, s), n in sorted(cnt.items())})
    sc = Counter((sub[i.id], i.split) for i in items if i.id in sub)
    print("subtype:", {f"{t}/{s}": n for (t, s), n in sorted(sc.items())})
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(
        "".join(json.dumps(asdict(i), ensure_ascii=False) + NL for i in items),
        encoding="utf-8",
    )
    print(f"wrote {len(items)} items -> {a.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
