"""Truy hồi nhiều (truy vấn x mốc ngày) và gộp kết quả."""

import asyncio
from datetime import date

from app.retrieval.search import TOP_PARENTS, Candidate, retrieve

MAX_RETRIEVE_CALLS = 6


def merge_slots(
    lists: list[list[Candidate]], top: int = TOP_PARENTS
) -> list[Candidate]:
    """Xen kẽ các danh sách (mỗi mốc một danh sách đã xếp hạng), bỏ trùng Điều cha, tối đa `top`."""
    out: dict[str, Candidate] = {}
    for rank in zip(*(lst + [None] * (TOP_PARENTS - len(lst)) for lst in lists)):
        for c in rank:
            if c is not None:
                out.setdefault(c.parent_id, c)
    return list(out.values())[:top]


def rrf_merge(
    lists: list[list[Candidate]], k: int = 50, top: int = TOP_PARENTS
) -> list[Candidate]:
    """Gộp theo RRF trên parent_id: điểm = sum 1/(k + hạng + 1); giữ Candidate có hạng tốt nhất."""
    score: dict[str, float] = {}
    best: dict[str, tuple[int, Candidate]] = {}
    for lst in lists:
        for rank, c in enumerate(lst):
            score[c.parent_id] = score.get(c.parent_id, 0.0) + 1 / (k + rank + 1)
            if c.parent_id not in best or rank < best[c.parent_id][0]:
                best[c.parent_id] = (rank, c)
    order = sorted(
        score, key=lambda p: -score[p]
    )  # sort ổn định: hòa điểm giữ thứ tự xuất hiện
    return [best[p][1] for p in order][:top]


async def retrieve_many(
    queries: list[str],
    as_ofs: list[date],
    gw,
    conn,
    index_version: int,
    online: bool,
    trace=None,
    pin_text: str | None = None,
) -> list[list[Candidate]]:
    # shortcut: cắt cứng 6 tổ hợp theo thứ tự (truy vấn trước, mốc sau), nâng cấp khi cần ưu tiên mốc ngày.
    combos = [(q, d) for q in queries for d in as_ofs][:MAX_RETRIEVE_CALLS]
    return list(
        await asyncio.gather(
            *(
                retrieve(
                    q,
                    d,
                    gw,
                    conn,
                    index_version,
                    online,
                    trace=trace,
                    pin_text=pin_text,
                )
                for q, d in combos
            )
        )
    )
