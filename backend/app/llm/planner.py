"""Planner: LLM viết lại câu hỏi thành truy vấn độc lập + truy vấn pháp lý + câu con. Đầu ra chỉ dùng làm chuỗi truy vấn."""

import asyncio
import re
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from app.config import PLAN_TIMEOUT_S, get_settings
from app.legal.dates import extract_as_ofs
from app.legal.normalize import nfc
from app.legal.refs import extract_refs
from app.llm.gateway import Gateway, LLMOffline
from app.llm.guard import strip_injection
from app.llm.prompt import _history, _load, _safe

_DIR = Path(__file__).parent / "prompts"
MAX_QUERY_CHARS = 300
MAX_SUB_CHARS = 200
MAX_SUBS = 3
# shortcut: luật cố định (ngưỡng độ dài + từ khóa so sánh), không học; nâng cấp khi có bộ phân loại huấn luyện.
GATE_MAX_CHARS = 110  # brief đề 220; hạ xuống 110 vì recall dev v1+v2 chỉ đạt khi đó
_COMPARE = re.compile(r"so sánh|khác nhau|khác gì|giữa .+ và | và ", re.IGNORECASE)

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


def planner_prompt() -> str:
    """Prompt planner đang dùng (`PLANNER_PROMPT`); ném ValueError nếu không có file."""
    name = get_settings().PLANNER_PROMPT
    if not (_DIR / f"{name}.md").is_file():
        raise ValueError(f"PLANNER_PROMPT không có file prompts/{name}.md")
    return _load(name)


def plan_messages(history: list[dict], question: str) -> list[dict]:
    turns = "\n".join(
        f"{'Người dùng' if m['role'] == 'user' else 'Trợ lý'}: {m['content']}"
        for m in _history(history)
    )
    user = (f"Hội thoại trước:\n{turns}\n\n" if turns else "") + (
        f"Câu hỏi: {_safe(question)}"
    )
    return [
        {"role": "system", "content": planner_prompt()},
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


def needs_planner(question: str, history: list[dict]) -> bool:
    """Cổng độ phức tạp, không I/O: True khi câu hỏi có dấu hiệu nhiều ý/nhiều mốc, hoặc là lượt hỏi nối tiếp.
    Luật tinh chỉnh trên dev v1+v2 (v3 chỉ để kiểm lại): từ ' và ' và một mốc thời gian đã đủ mở cổng."""
    q = nfc(question)
    today = date.today()
    return (
        any(m["role"] == "user" for m in history)
        or extract_as_ofs(q, today) != [today]  # có nêu mốc thời gian (một hoặc nhiều)
        or len({(r.dst_doc_code, r.dst_doc_number, r.article) for r in extract_refs(q)})
        >= 2
        or bool(_COMPARE.search(q))
        or q.count("?") >= 2
        or len(q) > GATE_MAX_CHARS
    )
