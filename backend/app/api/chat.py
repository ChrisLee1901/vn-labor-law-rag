"""POST /api/chat: kiểm tra đầu vào -> rate limit -> truy hồi (mọi thứ có thể lỗi HTTP) -> stream SSE (lỗi thành chunk `error`)."""

from typing import Any
import asyncio
import logging
import re
import time
from collections.abc import AsyncIterator
from dataclasses import dataclass, field
from datetime import date

import anyio
from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import StreamingResponse
from psycopg import AsyncConnection
from starlette.background import BackgroundTask

from app import ratelimit, stream
from app.api.deps import PooledReader, llm_online, read_json, refusal_tau, today_vn
from app.config import (
    CHAT_BUDGET_S,
    CONDENSE_TIMEOUT_S,
    PREFLIGHT_BUDGET_S,
    Settings,
    get_settings,
)
from app.db import active_index_version
from app.pii import redact_pii
from app.legal.dates import extract_as_of, extract_as_ofs
from app.legal.ids import is_appendix_id
from app.legal.normalize import nfc, question_key
from app.llm.guard import INJECTION_TEXT, strip_injection
from app.llm.citations import (
    REFUSAL_TEXT,
    check_citations,
    in_borderline_zone,
    infer_citations,
    should_refuse,
)
from app.llm.gateway import Gateway
from app.llm.grader import grade
from app.llm.planner import QueryPlan, make_plan, needs_planner
from app.llm.prompt import build_messages, condense_messages, prompt_version
from app.retrieval.correct import correct
from app.retrieval.expand import SourceDoc, expand
from app.retrieval.multi import (
    MAX_RETRIEVE_CALLS,
    merge_slots,
    retrieve_many,
    rrf_merge,
)
from app.retrieval.search import MAX_QUERY_CHARS, Candidate, retrieve
from app.tracing import Trace, run_bounded

log = logging.getLogger(__name__)
router = APIRouter()

MAX_Q, MAX_MESSAGES = 1000, 10
OFFLINE_TEXT = "Mô hình đang ngoại tuyến. Dưới đây là các điều luật liên quan nhất:"
CANNED_LABEL = "Câu trả lời đã lưu từ phiên trực tuyến."
OVERTIME_TEXT = "Mô hình trả lời quá lâu, vui lòng thử lại."
STREAM_ERROR = "Kết nối tới mô hình bị gián đoạn, vui lòng thử lại."
RATE_LIMITED = "Bạn hỏi hơi nhanh, vui lòng thử lại sau ít phút."
TEXT_ID = "t1"
DISCONNECT_POLL_EVERY = 8  # số delta giữa hai lần hỏi request.is_disconnected()
ABORT_FLUSH_S = 1.0
_DATE = re.compile(r"\d{4}-\d{2}-\d{2}")


@dataclass
class Plan:
    mode: str  # rag | offline | refused
    llm: str  # online | offline
    sources: list[tuple[str, str, str]] = field(
        default_factory=list
    )  # (sid, url, title)
    text: str | None = (
        None  # văn bản cố định (offline/refused/canned); None khi mode == rag
    )
    messages: list[dict] | None = None
    docs: list[SourceDoc] = field(default_factory=list)
    meta: dict = field(default_factory=dict)
    steps: list[dict] = field(default_factory=list)  # {"step", "detail"}


def _text(m: dict) -> str:
    parts = m.get("parts")
    if isinstance(parts, list):
        return "".join(
            p["text"]
            for p in parts
            if isinstance(p, dict)
            and p.get("type") == "text"
            and isinstance(p.get("text"), str)
        )
    return m["content"] if isinstance(m.get("content"), str) else ""


def parse_chat(body) -> tuple[str, list[dict], date | None]:
    """-> (câu hỏi đã NFC, lịch sử [{role, content}] không gồm câu hỏi, as_of). Sai thì HTTP 422 tiếng Việt."""

    def bad(msg: str):
        raise HTTPException(422, msg)

    if (
        not isinstance(body, dict)
        or not isinstance(body.get("messages"), list)
        or not body["messages"]
    ):
        bad("Cần ít nhất một tin nhắn.")
    msgs = body["messages"]
    if len(msgs) > MAX_MESSAGES:
        bad(f"Cuộc trò chuyện quá dài (tối đa {MAX_MESSAGES} tin nhắn).")
    if not all(
        isinstance(m, dict) and m.get("role") in ("user", "assistant") for m in msgs
    ):
        bad("Tin nhắn không hợp lệ.")
    if msgs[-1]["role"] != "user":
        bad("Tin nhắn cuối phải là của người dùng.")
    question = nfc(_text(msgs[-1])).strip()
    if not question:
        bad("Câu hỏi không được để trống.")
    if len(question) > MAX_Q:
        bad("Câu hỏi quá dài (tối đa 1000 ký tự).")
    history = [
        {"role": m["role"], "content": t}
        for m in msgs[:-1]
        if (t := nfc(_text(m)).strip())
    ]
    as_of: Any = body.get("as_of")
    if as_of is not None:
        try:
            if not (isinstance(as_of, str) and _DATE.fullmatch(as_of)):
                raise ValueError
            as_of = date.fromisoformat(as_of)
        except ValueError:
            bad("Ngày tra cứu không hợp lệ (định dạng YYYY-MM-DD).")
    return question, history, as_of  # pyright: ignore[reportReturnType]


def _source_parts(docs: list[SourceDoc]) -> list[tuple[str, str, str]]:
    out = []
    for s in docs:
        appendix = is_appendix_id(s.id)
        label = "Phụ lục" if appendix else "Điều"
        title = f"{s.doc_number or s.doc_code}, {label} {s.article}" + (
            f". {s.title}" if s.title else ""
        )
        out.append(
            (
                s.sid,
                f"/van-ban/{s.doc_code}#{'PL' if appendix else 'D'}{s.article}",
                title,
            )
        )
    return out


async def _canned(conn: AsyncConnection, question: str, llm: str) -> Plan | None:
    """`canned_answers.sources`: mảng {url, title}; sid gán S1..Sn theo thứ tự."""
    cur = await conn.execute(
        "select answer, sources from canned_answers where question_norm = %s",
        (question_key(question),),
    )
    row = await cur.fetchone()
    if not row or not row[0]:
        return None
    items = [
        s
        for s in (row[1] or [])
        if isinstance(s, dict)
        and isinstance(s.get("url"), str)
        and isinstance(s.get("title"), str)
    ]
    sources = [(f"S{i}", s["url"], s["title"]) for i, s in enumerate(items, 1)]
    return Plan("offline", llm, sources, f"{CANNED_LABEL}\n\n{row[0]}")


MAX_AS_OFS = 3


async def _insufficient(
    gw: Gateway,
    q: str,
    cands: list[Candidate],
    docs: list[SourceDoc],
    tau: float,
    steps: list[dict],
) -> bool:
    """Vùng biên rerank: grader nói ý duy nhất thiếu căn cứ thì từ chối. Lỗi/timeout (None) vẫn trả lời."""
    margin = get_settings().SUFFICIENCY_MARGIN
    if margin <= 0 or not docs or not in_borderline_zone(cands, tau, margin):
        return False
    g = await grade(gw, [q], docs)
    if g is None or g.missing != [0]:
        return False
    steps.append({"step": "check", "detail": "Nguồn chưa đủ để trả lời"})
    return True


async def _modular_candidates(
    plan: QueryPlan,
    question: str,
    as_ofs: list[date],
    gw: Gateway,
    conn: Any,
    iv: int,
    tau: float,
    trace: Trace,
    t0: float,
    steps: list[dict],
    meta: dict,
) -> list[SourceDoc]:
    """Truy hồi nhiều truy vấn x mốc -> expand -> (n >= 2) grader + một vòng correct. Ghi `steps` / `meta`; [] nghĩa là từ chối."""
    subs, n = plan.sub_questions, len(plan.sub_questions)
    if n >= 2:
        keep = (
            get_settings().PLANNER_KEEP_ORIGINAL
        )  # câu gốc làm thêm một truy vấn (đầu tiên)
        queries = list(dict.fromkeys([plan.standalone, *subs] if keep else subs))
        if len(queries) > len(subs) and len(queries) * len(as_ofs) > MAX_RETRIEVE_CALLS:
            queries = subs  # quá ngân sách: câu gốc nhường, không cắt mất câu con
    else:
        queries = list(dict.fromkeys([plan.standalone, plan.legal_query]))
    lists = await retrieve_many(
        queries,
        as_ofs,
        gw,
        conn,
        iv,
        True,
        trace=trace,
        pin_text=question[
            :MAX_QUERY_CHARS
        ],  # câu gốc: ID nêu rõ vẫn được ghim dù planner viết lại
    )
    if n >= 2:
        cands = merge_slots(lists)
    else:  # lists xếp theo (truy vấn, mốc): mỗi mốc gộp RRF các truy vấn của nó, rồi xen kẽ giữa các mốc
        cands = merge_slots(
            [rrf_merge(lists[j :: len(as_ofs)]) for j in range(len(as_ofs))]
        )
    scores = [c.rerank for c in cands if c.rerank is not None]
    steps.append(
        {
            "step": "search",
            "detail": f"Tìm theo {len(queries)} truy vấn",
            "score": max(scores) if scores else None,
        }
    )
    if not cands or should_refuse(cands, tau):
        return []
    as_of = as_ofs[0]
    max_extra = get_settings().EXPAND_MAX_EXTRA
    with trace.span("expand"):
        docs = await expand(
            [c.parent_id for c in cands], conn, iv, as_of, max_extra=max_extra
        )
    # shortcut: chỉ n < 2 (grader một truy vấn; n >= 2 đã có grader nhiều ý và nguy cơ từ chối nhầm), sweep hoặc task sau quyết định có mở rộng không.
    if n < 2 and await _insufficient(gw, subs[0], cands, docs, tau, steps):
        return []
    if (
        n < 2
        or get_settings().CORRECT_MAX_ROUNDS < 1
        or not docs
        or time.monotonic() - t0 >= PREFLIGHT_BUDGET_S
    ):
        return docs
    with trace.span("grade"):
        g = await grade(gw, subs, docs)
    if g is None:
        return docs
    if not g.missing:
        steps.append({"step": "check", "detail": "Đủ căn cứ cho mọi ý"})
        return docs
    i = g.missing[0]
    steps.append({"step": "check", "detail": f"Ý {i + 1} chưa có căn cứ"})
    if time.monotonic() - t0 >= PREFLIGHT_BUDGET_S:
        return docs
    parents = [c.parent_id for c in cands]
    with trace.span("correct"):
        new, action = await correct(
            subs[i], g.query, parents, gw, conn, iv, as_of, trace
        )
    meta.update(rounds=1, correct_action=action)
    if new:
        with trace.span("expand"):
            docs = await expand(
                parents + [c.parent_id for c in new],
                conn,
                iv,
                as_of,
                max_extra=max_extra,
            )
        if action == "follow_refs":
            steps.append(
                {"step": "follow_refs", "detail": ", ".join(c.parent_id for c in new)}
            )
        else:
            steps.append({"step": "retry", "detail": g.query or subs[i]})
    return docs


async def build_plan(
    request: Request,
    gw: Gateway,
    question: str,
    history: list[dict],
    as_of_req: date | None,
    trace: Trace,
) -> Plan:
    t0 = time.monotonic()
    online = await llm_online(gw)
    llm = "online" if online else "offline"
    today = today_vn()
    conn = PooledReader(
        request
    )  # mượn pool từng câu lệnh: không giữ kết nối khi chờ embed / rerank
    iv = await active_index_version(conn)  # type: ignore[arg-type]
    if not (question := strip_injection(question)):  # guard chạy trước planner
        meta = {
            "index_version": iv,
            "as_of": (as_of_req or today).isoformat(),
            "prompt_version": prompt_version(),
            "mode": "refused",
        }
        return Plan("refused", llm, text=INJECTION_TEXT, meta=meta)
    as_ofs = (
        [as_of_req] if as_of_req else extract_as_ofs(question[:MAX_QUERY_CHARS], today)
    )
    as_of = as_ofs[0]
    # shortcut: tối đa 3 mốc, nên mỗi mốc thêm một lượt embed + rerank; nâng cấp khi có câu hỏi so sánh > 3 mốc.
    extra_as_ofs = as_ofs[1:MAX_AS_OFS] if as_of_req is None and as_of != today else []
    search_q = question
    steps: list[dict] = []
    qplan = None
    cfg = get_settings()
    if (
        online
        and cfg.PLANNER_ENABLED
        and (not cfg.PLANNER_GATE or needs_planner(question, history))
    ):
        with trace.span("plan"):
            qplan = await make_plan(gw, history, question)
    has_user_turn = any(m["role"] == "user" for m in history)
    if qplan and cfg.PLANNER_N1_FALLBACK and len(qplan.sub_questions) < 2:
        # một ý: coi như không có planner; standalone thay cho condense từ lượt 2
        search_q = qplan.standalone if has_user_turn else question
        qplan = None
    elif qplan:
        search_q = qplan.standalone
        steps.append(
            {"step": "plan", "detail": f"Tách thành {len(qplan.sub_questions)} ý"}
        )
    elif online and has_user_turn:  # từ lượt hỏi thứ 2
        with trace.span("condense"):
            try:
                async with asyncio.timeout(CONDENSE_TIMEOUT_S):
                    condensed = nfc(
                        await gw.chat_once(condense_messages(history, question))
                    ).strip()
                search_q = condensed[:MAX_Q] or question
            except Exception as e:  # condense hỏng thì dùng câu hỏi gốc
                log.warning("condense failed, using raw question: %r", e)
    if (
        as_of_req is None and as_of == today
    ):  # câu hỏi không nêu ngày: lấy từ câu độc lập (chỉ từ lượt 2, planner không được tự thêm ngày) / lượt user trước
        for t in (
            *((search_q,) if has_user_turn else ()),
            *(m["content"] for m in reversed(history) if m["role"] == "user"),
        ):
            if (d := extract_as_of(t[:MAX_QUERY_CHARS], today)) != today:
                as_of = d
                break
    meta = {
        "index_version": iv,
        "as_of": as_of.isoformat(),
        "prompt_version": prompt_version(),
    }
    if qplan:
        meta.update(  # Langfuse nhận metadata nguyên văn: che PII ở đây
            sub_questions=[redact_pii(q) for q in qplan.sub_questions],
            rounds=0,
            correct_action=None,
        )
    if not online and (canned := await _canned(conn, question, llm)):  # type: ignore[arg-type]
        canned.meta = {**meta, "mode": "offline", "canned": True}
        return canned
    tau = await refusal_tau(conn)  # type: ignore[arg-type]
    docs: list[SourceDoc] = []
    if qplan:
        docs = await _modular_candidates(
            qplan,
            question,
            [as_of, *extra_as_ofs],
            gw,
            conn,
            iv,
            tau,
            trace,
            t0,
            steps,
            meta,
        )
    else:
        cands = await retrieve(
            search_q[:MAX_QUERY_CHARS],
            as_of,
            gw,
            conn,  # type: ignore[arg-type]
            iv,
            online,
            trace=trace,
            pin_text=question[:MAX_QUERY_CHARS],
        )
        if extra_as_ofs:  # câu hỏi nêu nhiều mốc ("năm 2026 và năm 2027"): mỗi mốc phải thấy văn bản hiệu lực của nó
            per_date = [cands]
            for d in extra_as_ofs:
                per_date.append(
                    await retrieve(
                        search_q[:MAX_QUERY_CHARS],
                        d,
                        gw,
                        conn,  # type: ignore[arg-type]
                        iv,
                        online,
                        trace=trace,
                        pin_text=question[:MAX_QUERY_CHARS],
                    )
                )
            cands = merge_slots(per_date)
        if cands and not should_refuse(cands, tau):
            with trace.span("expand"):
                docs = await expand(
                    [c.parent_id for c in cands],
                    conn,  # type: ignore[arg-type]
                    iv,
                    as_of,
                    max_extra=get_settings().EXPAND_MAX_EXTRA if online else 0,
                )
            if online and await _insufficient(gw, search_q, cands, docs, tau, steps):
                docs = []
    if not docs:
        return Plan(
            "refused",
            llm,
            text=REFUSAL_TEXT,
            meta={**meta, "mode": "refused"},
            steps=[s for s in steps if s["step"] == "check"],
        )
    sources = _source_parts(docs)
    if not online:
        listing = "\n".join(f"- [{sid}] {title}" for sid, _, title in sources)
        return Plan(
            "offline",
            llm,
            sources,
            f"{OFFLINE_TEXT}\n\n{listing}",
            docs=docs,
            meta={**meta, "mode": "offline"},
        )
    return Plan(
        "rag",
        llm,
        sources,
        messages=build_messages(
            question,
            docs,
            history,
            as_of,
            sub_questions=qplan.sub_questions if qplan else None,
        ),
        docs=docs,
        meta={**meta, "mode": "rag"},
        steps=steps,
    )


async def flush_trace(trace: Trace) -> None:
    """Flush Langfuse (chặn mạng nên chạy trong thread, có timeout). Đường thường: chạy làm BackgroundTask sau khi response đã đóng."""
    if trace.enabled:
        await run_bounded(trace.flush)


async def close_trace(
    trace: Trace,
    output: str | None = None,
    meta: dict | None = None,
    flush: bool = True,
) -> None:
    """Kết thúc trace. `flush=True` (đường hủy/lỗi, response không còn chạy được background): flush shield nhưng tối đa ABORT_FLUSH_S."""
    trace.finish(output, meta)
    if flush and trace.enabled:
        with anyio.move_on_after(ABORT_FLUSH_S, shield=True):
            await anyio.to_thread.run_sync(trace.flush, abandon_on_cancel=True)


class _Overtime(Exception):
    pass


async def _disconnected(request: Request | None) -> bool:
    if request is None:
        return False
    try:
        return await request.is_disconnected()
    except Exception:
        return False


async def event_stream(
    plan: Plan,
    gw: Gateway,
    trace: Trace,
    request: Request | None = None,
    deadline: float | None = None,
) -> AsyncIterator[bytes]:
    """`deadline`: thời điểm `time.monotonic()` phải xong (None = không giới hạn). Ngắt kết nối: dừng, đóng upstream, không phát gì thêm."""
    answer: list[str] = []
    upstream = None
    meta = dict(plan.meta)
    done = False
    try:
        try:
            yield stream.sse(stream.start("msg_" + trace.trace_id[:12]))
            yield stream.sse(stream.data_status(plan.llm, plan.mode))  # type: ignore[arg-type]
            if plan.steps:
                yield stream.sse(stream.data_steps(plan.steps))
            for sid, url, title in plan.sources:
                yield stream.sse(stream.source_url(sid, url, title))
            yield stream.sse(stream.text_start(TEXT_ID))
            if plan.mode == "rag":
                upstream = gw.chat_stream(plan.messages or [])
                it = upstream.__aiter__()
                n = 0
                with trace.span("llm"):
                    while True:
                        if n % DISCONNECT_POLL_EVERY == 0 and await _disconnected(
                            request
                        ):
                            meta["disconnected"] = True
                            return
                        left = None if deadline is None else deadline - time.monotonic()
                        if left is not None and left <= 0:
                            raise _Overtime
                        try:
                            async with asyncio.timeout(left) as scope:
                                delta = await anext(it)
                        except StopAsyncIteration:
                            break
                        except TimeoutError:
                            if scope.expired():  # pyright: ignore[reportPossiblyUnboundVariable]
                                raise _Overtime from None
                            raise
                        n += 1
                        answer.append(delta)
                        yield stream.sse(stream.text_delta(TEXT_ID, delta))
            else:
                answer.append(plan.text or "")
                yield stream.sse(stream.text_delta(TEXT_ID, plan.text or ""))
            if plan.mode == "rag" and get_settings().CITE_INFER:
                inferred = infer_citations("".join(answer), plan.docs)
                if inferred:
                    tag = f"\n\nCăn cứ: [{', '.join(inferred)}]"
                    answer.append(tag)
                    meta["cite_inferred"] = True
                    yield stream.sse(stream.text_delta(TEXT_ID, tag))
            yield stream.sse(stream.text_end(TEXT_ID))
            if plan.mode == "rag":
                rep = check_citations("".join(answer), plan.docs)
                if rep.invalid or rep.article_mismatch:
                    yield stream.sse(
                        stream.data_citation_warning(rep.invalid, rep.article_mismatch)
                    )
            yield stream.sse(stream.data_trace(trace.trace_id))
            yield stream.sse(stream.finish())
        except _Overtime:
            meta["error"] = "timeout"
            yield stream.sse(stream.error(OVERTIME_TEXT))
        except Exception as e:  # sau `start`: báo lỗi trong stream, không có `finish`
            log.warning("chat stream failed: %r", e)
            meta["error"] = type(e).__name__
            yield stream.sse(stream.error(STREAM_ERROR))
        yield stream.DONE
        done = True  # tới đây tức là response đã gửi hết; flush do BackgroundTask lo
    finally:  # chạy cả khi client ngắt kết nối (hủy / GeneratorExit)
        with anyio.CancelScope(shield=True):
            if upstream is not None:
                try:
                    await upstream.aclose()  # pyright: ignore[reportAttributeAccessIssue]
                except Exception:
                    log.debug("upstream close failed", exc_info=True)
        await close_trace(trace, "".join(answer), meta, flush=not done)


@router.post("/api/chat")
async def chat(request: Request, settings: Settings = Depends(get_settings)):
    deadline = time.monotonic() + CHAT_BUDGET_S
    question, history, as_of = parse_chat(await read_json(request))
    if not await ratelimit.check(
        ratelimit.client_ip(request), settings=settings, client=request.app.state.http
    ):
        raise HTTPException(429, RATE_LIMITED)
    gw: Gateway = request.app.state.gw
    trace = Trace(question, settings)
    try:
        plan = await build_plan(request, gw, question, history, as_of, trace)
    except BaseException as e:
        await close_trace(trace, None, {"error": type(e).__name__})
        raise
    return StreamingResponse(
        event_stream(plan, gw, trace, request, deadline),
        headers=stream.STREAM_HEADERS,
        background=BackgroundTask(flush_trace, trace),
    )
