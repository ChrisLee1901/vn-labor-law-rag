"""Planner: LLM viết lại câu hỏi thành truy vấn độc lập + truy vấn pháp lý + câu con. Đầu ra chỉ dùng làm chuỗi truy vấn."""

import asyncio
from dataclasses import dataclass
from pathlib import Path

from app.config import PLAN_TIMEOUT_S
from app.legal.normalize import nfc
from app.llm.gateway import Gateway, LLMOffline
from app.llm.guard import strip_injection
from app.llm.prompt import _history, _safe

_PLANNER = (
    (Path(__file__).parent / "prompts" / "planner_v1.md")
    .read_text(encoding="utf-8")
    .strip()
)
MAX_QUERY_CHARS = 300
MAX_SUB_CHARS = 200
MAX_SUBS = 3

PLAN_SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "required": ["standalone", "legal_query", "sub_questions"],
    "properties": {
        "standalone": {"type": "string", "maxLength": MAX_QUERY_CHARS},
        "legal_query": {"type": "string", "maxLength": MAX_QUERY_CHARS},
        "sub_questions": {
            "type": "array",
            "minItems": 1,
            "maxItems": MAX_SUBS,
            "items": {"type": "string", "maxLength": MAX_SUB_CHARS},
        },
    },
}


@dataclass
class QueryPlan:
    standalone: str
    legal_query: str
    sub_questions: list[str]


def plan_messages(history: list[dict], question: str) -> list[dict]:
    turns = "\n".join(
        f"{'Người dùng' if m['role'] == 'user' else 'Trợ lý'}: {m['content']}"
        for m in _history(history)
    )
    user = (f"Hội thoại trước:\n{turns}\n\n" if turns else "") + (
        f"Câu hỏi: {_safe(question)}"
    )
    return [
        {"role": "system", "content": _PLANNER},
        {"role": "user", "content": user},
    ]


def _clean(s: str, n: int) -> str:
    return strip_injection(" ".join(nfc(s).split())[:n].strip())


async def make_plan(
    gw: Gateway, history: list[dict], question: str
) -> QueryPlan | None:
    """None khi gateway lỗi/quá hạn/trả sai kiểu; người gọi rơi về câu hỏi gốc."""
    try:
        async with asyncio.timeout(PLAN_TIMEOUT_S):
            raw = await gw.chat_json(plan_messages(history, question), PLAN_SCHEMA)
    except (LLMOffline, TimeoutError):
        return None
    subs = raw.get("sub_questions")
    if (
        not isinstance(raw.get("standalone"), str)
        or not isinstance(raw.get("legal_query"), str)
        or not isinstance(subs, list)
        or not all(isinstance(s, str) for s in subs)
    ):
        return None
    standalone = _clean(raw["standalone"], MAX_QUERY_CHARS) or nfc(question)
    legal_query = _clean(raw["legal_query"], MAX_QUERY_CHARS) or standalone
    cleaned = (_clean(s, MAX_SUB_CHARS) for s in subs)
    out = list(dict.fromkeys(s for s in cleaned if s))[:MAX_SUBS]
    return QueryPlan(standalone, legal_query, out or [standalone])
