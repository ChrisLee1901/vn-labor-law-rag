"""Một vòng sửa lỗi: theo tham chiếu từ các Điều đã chọn, hoặc tìm lại bằng câu hỏi thiếu."""

import asyncio
from datetime import date

from app.config import RERANK_TIMEOUT_S
from app.llm.gateway import LLMOffline
from app.retrieval.expand import ref_neighbors
from app.retrieval.search import MAX_RERANK_CHARS, Candidate, retrieve

MAX_CORRECT = 2


async def correct(
    missing_q: str,
    query: str | None,
    parent_ids: list[str],
    gw,
    conn,
    index_version: int,
    as_of: date,
    trace=None,
) -> tuple[list[Candidate], str]:
    """Trả (ứng viên bổ sung, "follow_refs" | "search" | "none"). Gateway lỗi hoặc quá hạn -> ([], "none")."""
    try:
        nb = await ref_neighbors(parent_ids, conn, index_version, as_of)
        if nb:
            cur = await conn.execute(
                "select id, coalesce(title,'') || E'\n' || coalesce(content,'') "
                "from articles where index_version = %s and id = any(%s)",
                (index_version, nb),
            )
            text = dict(await cur.fetchall())
            ids = [i for i in nb if i in text]
            if ids:
                async with asyncio.timeout(RERANK_TIMEOUT_S):
                    ranked = await gw.rerank(
                        missing_q, [text[i][:MAX_RERANK_CHARS] for i in ids], len(ids)
                    )
                top = sorted((r for r in ranked if r[1] > 0), key=lambda r: -r[1])
                cands = [
                    Candidate(ids[i], ids[i], 0.0, s) for i, s in top[:MAX_CORRECT]
                ]
                if cands:
                    return cands, "follow_refs"
        found = await retrieve(
            query or missing_q, as_of, gw, conn, index_version, online=True, trace=trace
        )
        cands = [x for x in found if x.parent_id not in parent_ids][:MAX_CORRECT]
        if cands:
            return cands, "search"
    except (LLMOffline, TimeoutError):
        pass
    return [], "none"
