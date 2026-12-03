from datetime import date

from app.legal.dates import extract_as_of

T = date(2026, 11, 22)


def test_extract_as_of():
    assert extract_as_of("từ 1/1/2027 lương tối thiểu vùng I", T) == date(2027, 1, 1)
    assert extract_as_of("từ ngày 01/01/2027 lương", T) == date(2027, 1, 1)
    assert extract_as_of("lương tối thiểu vùng I", T) == T


def test_year_only():
    assert extract_as_of("lương năm 2027", T) == date(2027, 1, 1)
    assert extract_as_of("lương năm 2025", T) == date(2025, 12, 31)
    assert extract_as_of("lương năm 2026", T) == date(2026, 12, 31)


def test_year_in_law_name_ignored_and_bad_dates():
    assert extract_as_of("Luật Bảo hiểm xã hội năm 2014 quy định gì", T) == T
    assert extract_as_of("từ 31/2/2027", T) == T


def test_year_not_cancelled_by_unrelated_words():
    for q in (
        "hệ số lương năm 2027 là bao nhiêu",
        "theo nghị định mới, lương tối thiểu năm 2027",
        "pháp luật về lương năm 2027",
        "theo luật, lương tối thiểu năm 2027",
    ):
        assert extract_as_of(q, T) == date(2027, 1, 1), q
    assert extract_as_of("Bộ luật Lao động năm 2019 quy định gì", T) == T


def test_unaccented_and_nfd():
    import unicodedata

    assert extract_as_of("luong toi thieu nam 2027", T) == date(2027, 1, 1)
    assert extract_as_of("tu ngay 01/01/2027 luong", T) == date(2027, 1, 1)
    assert extract_as_of(unicodedata.normalize("NFD", "lương năm 2027"), T) == date(
        2027, 1, 1
    )
    assert extract_as_of("Luat bao hiem xa hoi nam 2014", T) == T


def test_other_date_formats():
    assert extract_as_of("ngày 1 tháng 7 năm 2027 lương", T) == date(2027, 7, 1)
    assert extract_as_of("từ tháng 7/2027", T) == date(2027, 7, 1)
    assert extract_as_of("từ tháng 7 năm 2027", T) == date(2027, 7, 1)
    assert extract_as_of("từ 1-1-2027", T) == date(2027, 1, 1)
    assert extract_as_of("từ 01.01.2027", T) == date(2027, 1, 1)
    assert extract_as_of("Nghị định 145/2020/NĐ-CP quy định gì", T) == T


def test_target_year_after_decree_keyword_is_kept():
    assert extract_as_of(
        "Mức lương tối thiểu theo nghị định năm 2027 là bao nhiêu?", T
    ) == date(2027, 1, 1)


def test_document_citation_date_is_not_as_of():
    for q in (
        "Nghị định 145/2020/NĐ-CP ngày 14/12/2020 quy định gì",
        "Nghị định 145 năm 2020 quy định gì",
        "Nghị định 293/2025/NĐ-CP ngày 10 tháng 11 năm 2025 quy định gì",
        "Thông tư 10 năm 2020 hướng dẫn gì",
        "Bộ luật Lao động số 45/2019/QH14 ngày 20/11/2019 quy định thử việc?",
        "Luật BHXH 41/2024/QH15 ngày 29 tháng 6 năm 2024 quy định gì",
    ):
        assert extract_as_of(q, T) == T, q
    # ngày thật cách xa số hiệu vẫn được nhận
    assert extract_as_of("Nghị định 145/2020/NĐ-CP, từ 1/1/2027 lương?", T) == date(
        2027, 1, 1
    )


def test_extract_as_ofs_multiple_years_in_order():
    from app.legal.dates import extract_as_ofs

    assert extract_as_ofs("vùng II năm 2026 và năm 2027 chênh nhau bao nhiêu", T) == [
        date(2026, 12, 31),
        date(2027, 1, 1),
    ]
    assert extract_as_ofs("năm 2027 so với năm 2027", T) == [
        date(2027, 1, 1)
    ]  # trùng thì gộp
    assert extract_as_ofs("lương tối thiểu vùng I", T) == [T]


def test_extract_as_ofs_uses_most_specific_tier_only():
    from app.legal.dates import extract_as_ofs

    # tháng/năm cụ thể thắng năm trần: giữ hành vi cũ của q004
    assert extract_as_ofs(
        "Tháng 2/2027 thì nghị định lương tối thiểu năm 2026 còn áp dụng không", T
    ) == [date(2027, 2, 1)]
