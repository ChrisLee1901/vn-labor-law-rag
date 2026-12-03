"""Cặp Điều có liên kết (legal_refs) làm nguyên liệu soạn golden v2 (multi_hop/compare)."""

import argparse
import json
from pathlib import Path

import pyarrow.parquet as pq
from app.legal.ids import make_id, parse_id

MAX_CHARS = 1500


def pair_candidates(index_dir: Path, version: int = 1) -> list[dict]:
    # shortcut: không đọc legal_docs (hiệu lực kiểm ở validate/soạn), Điều có hậu tố (2a) bị bỏ, khi nào cần thì mở rộng
    index_dir = Path(index_dir)
    arts = {
        a["id"]: a
        for a in pq.read_table(index_dir / f"v{version}.articles.parquet").to_pylist()
    }
    seen: set[tuple[str, str]] = set()
    out = []
    for r in pq.read_table(index_dir / f"v{version}.legal_refs.parquet").to_pylist():
        if not r["dst_doc_code"] or r["dst_article"] is None:
            continue
        code, art, _, _ = parse_id(r["src_id"])
        src, dst = make_id(code, art), make_id(r["dst_doc_code"], r["dst_article"])
        if src == dst or (src, dst) in seen or src not in arts or dst not in arts:
            continue
        seen.add((src, dst))
        s, d = arts[src], arts[dst]
        out.append(
            {
                "src": src,
                "dst": dst,
                "rel": r["rel"],
                "src_title": s["title"],
                "src_text": s["content"][:MAX_CHARS],
                "dst_title": d["title"],
                "dst_text": d["content"][:MAX_CHARS],
            }
        )
    out.sort(key=lambda p: p["rel"] != "details")  # sort ổn định
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--index", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--version", type=int, default=1)
    a = ap.parse_args()
    pairs = pair_candidates(a.index, a.version)
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(
        "".join(json.dumps(p, ensure_ascii=False) + "\n" for p in pairs),
        encoding="utf-8",
    )
    print(f"{len(pairs)} pairs -> {a.out}")
