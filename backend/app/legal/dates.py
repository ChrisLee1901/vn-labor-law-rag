"""Suy ra ngày hiệu lực (`as_of`) mà người dùng hỏi từ câu hỏi."""

import re
from datetime import date, timedelta

from app.legal.normalize import nfc, strip_diacritics

# Chạy trên văn bản đã NFC + bỏ dấu + chữ thường, nên hỗ trợ cả câu hỏi không dấu.
_DMY = re.compile(r"(?<![\d/.-])(\d{1,2})[/.-](\d{1,2})[/.-](\d{4})(?![\d/.-])")
_LONG = re.compile(r"\b(\d{1,2})\s+thang\s+(\d{1,2})\s+nam\s+(\d{4})\b")
_MONTH = re.compile(r"\bthang\s+(\d{1,2})\s*(?:/|\s+nam\s+)(\d{4})\b")
_YEAR = re.compile(r"\bnam\s+(\d{4})\b")
# "Luật BHXH năm 2014" là tên văn bản: "luật" (không phải "pháp luật") cách "năm" tối đa 25 ký tự, không ngắt mệnh đề.
_LAW_BEFORE = re.compile(
    r"(?<!phap )(?:\bluat\b|\b(?:nghi dinh|thong tu)\s+(?:so\s+)?\d)[^,;.]{0,25}$"
)
# Ngày ban hành ngay sau số hiệu ("145/2020/NĐ-CP ngày 14/12/2020") không phải ngày tra cứu.
_CITED = re.compile(
    r"\d+/\d{4}/[a-zđ0-9-]+[\s,]*(?:ngay\s*)?"
    r"(?:\d{1,2}[/.-]\d{1,2}[/.-]\d{4}|\d{1,2}\s+thang\s+\d{1,2}\s+nam\s+\d{4})"
)
# Mốc tương đối ("năm sau", "tháng trước"); không tính khi theo sau là "khi"/"do" ("năm sau khi nghỉ").
# Có dấu thì khớp trên chữ có dấu để "tôi/tối/sáu" không bị nhầm với "tới/sau".
# shortcut: câu hỏi hoàn toàn không dấu thì "toi"=tôi/tới, "sau"=sáu/sau mơ hồ (chấp nhận "tháng toi" = tháng tới), nâng cấp: cần mô hình ngôn ngữ.
_REL = r"(?<!\w)({}\s+(?:{})|sang\s+{}|{}\s+(?:{}))(?!\w)(?!\s+(?:khi|do)(?!\w))"
_RELATIVE = re.compile(
    _REL.format("nam", "sau|toi|nay|ngoai|truoc", "nam", "thang", "sau|toi|truoc")
)
_RELATIVE_ACCENT = re.compile(
    _REL.format("năm", "sau|tới|nay|ngoái|trước", "năm", "tháng", "sau|tới|trước")
)
# Từ ngay trước cụm là số đếm ("2 năm trước", "vài năm sau") thì đó là khoảng thời gian, không phải mốc.
_COUNT = {"mot", "hai", "ba", "bon", "nam", "sau", "vai", "may", "nhieu", "cac"}


def _date(y: int, m: int, d: int) -> date | None:
    try:
        return date(y, m, d)
    except ValueError:
        return None


def _relative(q: str, today: date) -> list[date]:
    n = nfc(q).lower()
    plain = strip_diacritics(n)
    rx = _RELATIVE if n == plain else _RELATIVE_ACCENT
    found: list[date] = []
    for m in rx.finditer(n):
        prev = strip_diacritics(n[: m.start()]).split()[-1:]
        if prev and (prev[0].isdigit() or prev[0] in _COUNT):
            continue
        w = strip_diacritics(m[1]).split()
        if w[0] == "thang":
            first = date(today.year, today.month, 1)
            found.append(
                (first - timedelta(days=1))
                if w[1] == "truoc"
                else date(today.year + today.month // 12, today.month % 12 + 1, 1)
            )
        elif w[-1] in ("sau", "toi") or w[0] == "sang":
            found.append(date(today.year + 1, 1, 1))
        elif w[-1] == "nay":
            found.append(today)
        else:
            found.append(date(today.year - 1, 12, 31))
    return list(dict.fromkeys(found))


def extract_as_ofs(q: str, today: date) -> list[date]:
    """Mọi mốc cùng mức chính xác cao nhất trong câu, theo thứ tự xuất hiện, bỏ trùng; không có thì [today].
    "năm 2026 và năm 2027" -> [2026-12-31, 2027-01-01]; mức cao hơn (ngày đủ > tháng/năm > năm) thắng.
    Mốc tương đối ("năm sau", "tháng trước") chỉ dùng khi không có mốc tuyệt đối."""
    n = strip_diacritics(nfc(q)).lower()
    n = _CITED.sub(" ", n)
    for rx in (_DMY, _LONG):
        found = [
            d for m in rx.finditer(n) if (d := _date(int(m[3]), int(m[2]), int(m[1])))
        ]
        if found:
            return list(dict.fromkeys(found))
    found = [d for m in _MONTH.finditer(n) if (d := _date(int(m[2]), int(m[1]), 1))]
    if found:
        return list(dict.fromkeys(found))
    found = []
    for m in _YEAR.finditer(n):
        y = int(m[1])
        if 1990 <= y <= 2100 and not _LAW_BEFORE.search(n[: m.start()]):
            found.append(date(y, 1, 1) if y > today.year else date(y, 12, 31))
    return list(dict.fromkeys(found)) or _relative(q, today) or [today]


def extract_as_of(q: str, today: date) -> date:
    """ "từ 1/1/2027" -> 2027-01-01; "năm 2027" -> 2027-01-01 nếu năm > năm nay, ngược lại 31/12; mặc định `today`.
    Nhiều mốc thì lấy mốc đầu (xem `extract_as_ofs`)."""
    return extract_as_ofs(q, today)[0]
