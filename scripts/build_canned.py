"""Sinh câu trả lời dựng sẵn cho chế độ offline: hỏi backend đang chạy (LLM bật), lưu vào `canned_answers`.

Cần backend local trỏ vào DB thật và gateway Kaggle bật:
  (backend/) uv run uvicorn app.main:app --port 8000
  (repo/)    uv run --project pipelines python scripts/build_canned.py --base http://127.0.0.1:8000
Đọc DATABASE_URL từ môi trường. Chỉ lưu câu có `finish`, mode rag, llm online, có nguồn. Ghi latency vào eval/results/latency_live.md.
"""

import argparse
import json
import os
import statistics
import sys
import time
from pathlib import Path

import httpx
import psycopg

SUGGESTED = [
    "Năm 2026, lương tối thiểu tháng vùng I là bao nhiêu?",
    "Từ 1/1/2027, lương tối thiểu tháng vùng I là bao nhiêu?",
    "Công ty sắp họp xử lý kỷ luật tôi. Họ phải báo trước ít nhất mấy ngày, và trong buổi họp tôi có quyền gì?",
    "Vị trí cần bằng cao đẳng trở lên thì thử việc tối đa bao nhiêu ngày?",
    "Vợ sinh thường một bé thì chồng đang đóng BHXH được nghỉ hưởng thai sản mấy ngày?",
    "Hợp đồng 6 tháng và hợp đồng 2 năm thì thời gian báo trước khi nghỉ việc khác nhau thế nào?",
]
FEATURED = [
    "Người lao động đơn phương chấm dứt hợp đồng không xác định thời hạn phải báo trước bao nhiêu ngày?",
    "Thời giờ làm việc bình thường tối đa một ngày và một tuần là bao nhiêu?",
    "Làm thêm giờ vào ngày thường được trả lương ít nhất bao nhiêu phần trăm?",
    "Lao động nữ sinh con được nghỉ thai sản bao lâu?",
    "Người lao động làm đủ 12 tháng được nghỉ phép năm bao nhiêu ngày?",
    "Điều kiện để hưởng trợ cấp thất nghiệp là gì?",
    "Người lao động phải đóng bảo hiểm xã hội bắt buộc bao nhiêu phần trăm tiền lương?",
    "Tiền lương thử việc tối thiểu bằng bao nhiêu phần trăm lương của công việc đó?",
    "Trợ cấp thôi việc được tính như thế nào?",
    "Người sử dụng lao động có được sa thải người lao động đang nghỉ thai sản không?",
]


def question_key(q: str) -> str:
    # phải khớp backend/app/legal/normalize.question_key
    import unicodedata

    q = unicodedata.normalize("NFC", q)
    return " ".join(q.lower().split()).rstrip("? ").strip()


def parse_sse(lines, t0, now=time.perf_counter):
    """-> dict(text, sources[{url,title}], llm, mode, finished, error, ttft, total)."""
    r = {"text": "", "sources": [], "llm": None, "mode": None, "finished": False, "error": None, "ttft": None, "total": None}
    parts = []
    for line in lines:
        if not line.startswith("data:"):
            continue
        payload = line[5:].strip()
        if payload == "[DONE]":
            r["total"] = now() - t0
            break
        p = json.loads(payload)
        t = p.get("type")
        if t == "data-status":
            r["llm"], r["mode"] = p["data"].get("llm"), p["data"].get("mode")
        elif t == "source-url":
            r["sources"].append({"url": p["url"], "title": p.get("title", "")})
        elif t == "text-delta":
            if r["ttft"] is None:
                r["ttft"] = now() - t0
            parts.append(p["delta"])
        elif t == "finish":
            r["finished"] = True
        elif t == "error":
            r["error"] = str(p.get("errorText") or "error")
    r["text"] = "".join(parts)
    return r


def selfcheck():
    ev = ['data: {"type":"data-status","data":{"llm":"online","mode":"rag"}}',
          'data: {"type":"source-url","sourceId":"S1","url":"u","title":"Điều 1"}',
          'data: {"type":"text-delta","delta":"a"}', 'data: {"type":"text-delta","delta":"b"}',
          'data: {"type":"finish"}', "data: [DONE]"]
    r = parse_sse(ev, 0.0, now=lambda: 1.0)
    assert r["text"] == "ab" and r["sources"] == [{"url": "u", "title": "Điều 1"}] and r["finished"] and r["mode"] == "rag"
    assert question_key("  Lương  tối thiểu? ") == "lương tối thiểu"


def ask(base, q):
    t0 = time.perf_counter()
    body = {"messages": [{"role": "user", "parts": [{"type": "text", "text": q}]}]}
    with httpx.stream("POST", f"{base}/api/chat", json=body, timeout=180) as resp:
        resp.raise_for_status()
        return parse_sse(resp.iter_lines(), t0)


def main():
    if "--selftest" in sys.argv:
        selfcheck()
        print("ok")
        return 0
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="http://127.0.0.1:8000")
    ap.add_argument("--out", default="eval/results/latency_live.md")
    a = ap.parse_args()
    rows, saved = [], 0
    with psycopg.connect(os.environ["DATABASE_URL"], autocommit=True, prepare_threshold=None) as conn:
        for q in SUGGESTED + FEATURED:
            r = ask(a.base, q)
            ok = r["finished"] and not r["error"] and r["mode"] == "rag" and r["llm"] == "online" and r["text"].strip() and r["sources"]
            print(("LƯU " if ok else "BỎ  "), f"ttft={r['ttft'] and round(r['ttft'], 2)} total={r['total'] and round(r['total'], 2)} mode={r['mode']} err={r['error']} | {q[:70]}")
            if ok:
                conn.execute(
                    "insert into canned_answers(question_norm, answer, sources) values (%s,%s,%s) "
                    "on conflict (question_norm) do update set answer=excluded.answer, sources=excluded.sources, created_at=now()",
                    (question_key(q), r["text"], json.dumps(r["sources"], ensure_ascii=False)),
                )
                saved += 1
                rows.append((r["ttft"], r["total"]))
    if rows:
        tt, tot = sorted(x[0] for x in rows), sorted(x[1] for x in rows)
        p = lambda v, f: v[min(len(v) - 1, int(f * len(v)))]
        Path(a.out).write_text(
            "# Latency chạy thật (backend local -> Supabase -> gateway Kaggle)\n\n"
            f"n={len(rows)} câu, giây.\n\n| | p50 | p95 |\n|---|---|---|\n"
            f"| TTFT | {statistics.median(tt):.2f} | {p(tt, .95):.2f} |\n| Tổng | {statistics.median(tot):.2f} | {p(tot, .95):.2f} |\n\n"
            "Lưu ý: gọi từ máy dev (không qua Vercel), nên cộng thêm độ trễ mạng tới Sydney khi deploy.\n",
            encoding="utf-8",
        )
    print(f"đã lưu {saved}/{len(SUGGESTED) + len(FEATURED)} câu")
    return 0 if saved else 1


if __name__ == "__main__":
    sys.exit(main())
