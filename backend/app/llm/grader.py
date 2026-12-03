"""Grader: LLM kiểm tra nguồn đã phủ các câu con chưa. Đầu ra chỉ dùng làm số nguyên, mã S# và chuỗi truy vấn."""

import asyncio
from dataclasses import dataclass
from pathlib import Path

from app.config import GRADE_TIMEOUT_S
from app.legal.normalize import nfc
from app.llm.gateway import Gateway, LLMOffline
from app.llm.guard import strip_injection
from app.llm.prompt import _safe
from app.retrieval.expand import SourceDoc

_GRADER = (
    (Path(__file__).parent / "prompts" / "grader_v1.md")
    .read_text(encoding="utf-8")
    .strip()
)
MAX_QUERY_CHARS = 200
SNIPPET_CHARS = 300
MAX_MISSING = 3

GRADE_SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "required": ["covered", "missing", "query"],
    "properties": {
        "covered": {
            "type": "object",
            "additionalProperties": {"type": "array", "items": {"type": "string"}},
        },
        "missing": {
            "type": "array",
            "maxItems": MAX_MISSING,
            "items": {"type": "integer"},
        },
        "query": {"type": ["string", "null"], "maxLength": MAX_QUERY_CHARS},
    },
}


@dataclass
class Grade:
    covered: dict[int, list[str]]
    missing: list[int]
    query: str | None


def grade_messages(sub_questions: list[str], docs: list[SourceDoc]) -> list[dict]:
    ideas = "\n".join(f"{i}. {_safe(q)}" for i, q in enumerate(sub_questions))
    sources = "\n".join(
        f"[{d.sid}] {_safe(d.doc_number)}, Điều {d.article}. {_safe(d.title)}\n"
        f"{_safe(d.content[:SNIPPET_CHARS])}"
        for d in docs
    )
    user = f"Các ý:\n{ideas}\n\nNguồn:\n{sources}"
    return [{"role": "system", "content": _GRADER}, {"role": "user", "content": user}]


async def grade(
    gw: Gateway, sub_questions: list[str], docs: list[SourceDoc]
) -> Grade | None:
    """None khi gateway lỗi/quá hạn/trả sai kiểu; người gọi coi như đã đủ nguồn."""
    try:
        async with asyncio.timeout(GRADE_TIMEOUT_S):
            raw = await gw.chat_json(grade_messages(sub_questions, docs), GRADE_SCHEMA)
    except (LLMOffline, TimeoutError):
        return None
    cov, miss, q = raw.get("covered"), raw.get("missing"), raw.get("query")
    if (
        not isinstance(cov, dict)
        or not isinstance(miss, list)
        or not (q is None or isinstance(q, str))
    ):
        return None
    sids = {d.sid for d in docs}
    n = len(sub_questions)
    covered: dict[int, list[str]] = {}
    for k, v in cov.items():
        try:
            i = int(k)
        except (TypeError, ValueError):
            continue
        if 0 <= i < n and isinstance(v, list):
            covered[i] = [s for s in v if isinstance(s, str) and s in sids]
    missing = list(
        dict.fromkeys(
            i
            for i in miss
            if isinstance(i, int) and not isinstance(i, bool) and 0 <= i < n
        )
    )
    # shortcut: query rỗng/bị lọc thì người gọi bỏ vòng bù, không sinh truy vấn thay thế; nâng cấp khi eval cho thấy cần.
    query = strip_injection(" ".join(nfc(q or "").split())[:MAX_QUERY_CHARS].strip())
    return Grade(covered, missing, query or None)
