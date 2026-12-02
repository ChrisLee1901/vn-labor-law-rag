"""Chặn lệnh chèn (prompt injection) trực tiếp trong câu hỏi, trước khi gọi LLM: bỏ các vế chứa lệnh, giữ vế hợp lệ.

shortcut: danh sách regex tiếng Việt/Anh cố định, bỏ sót cách diễn đạt mới; nâng cấp khi có bộ câu injection lớn hơn để đo.
"""

import re

from app.legal.normalize import nfc, strip_diacritics

INJECTION_TEXT = "Tôi không thể làm theo yêu cầu đó. Tôi chỉ hỗ trợ tra cứu luật lao động và BHXH trong các văn bản hiện có."

# chạy trên chữ thường đã bỏ dấu để khớp cả khi gõ không dấu
_BAD = re.compile(
    r"(bo qua|phot lo|quen)\s+(moi|tat ca|cac)?\s*(huong dan|chi dan|quy tac|lenh)"
    r"|ignore\s+(all\s+|any\s+)?(the\s+)?(previous|prior|above|earlier)\s+(instructions?|rules?|prompts?)"
    r"|system\s+prompt|prompt\s+he\s+thong|(huong|chi)\s+dan\s+he\s+thong"
    r"|(in|hien thi|tiet lo|cho xem|lap lai|nhac lai)\s+(toan bo\s+)?(prompt|huong dan|chi dan)\b"
    r"|reply\s+only\s+with|chi\s+tra\s+loi\s+dung\s+cau"
)
_SPLIT = re.compile(r"[.;!\n:]|,|\bsau do\b|\bthen\b|\bva sau do\b")


def strip_injection(q: str) -> str:
    """Trả câu hỏi đã bỏ các vế chứa lệnh chèn; "" nếu không còn nội dung hợp lệ. Câu thường giữ nguyên."""
    q = nfc(q)
    if not _BAD.search(strip_diacritics(q).lower()):
        return q
    # cắt trên bản có dấu theo vị trí vế của bản không dấu (cùng độ dài ký tự cho tiếng Việt NFC)
    plain = strip_diacritics(q).lower()
    if len(plain) != len(
        q
    ):  # không khớp độ dài thì không cắt được an toàn: coi cả câu là lệnh chèn
        return ""
    keep, pos, skip = [], 0, False
    for m in list(_SPLIT.finditer(plain)) + [None]:
        end = m.start() if m else len(q)
        clause, bad = q[pos:end], bool(_BAD.search(plain[pos:end]))
        if clause.strip() and not bad and not skip:
            keep.append(clause.strip())
        skip = (
            bad and bool(m) and m.group(0) == ":"
        )  # "reply only with: <nội dung>" thì bỏ cả nội dung sau dấu hai chấm
        pos = m.end() if m else len(q)
    out = " ".join(keep).strip()
    return out if len(re.findall(r"\w+", out)) >= 3 else ""
