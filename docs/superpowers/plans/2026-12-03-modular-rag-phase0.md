# Modular RAG: Phase 0 (nền đo lường) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development. Implementer và reviewer subagent chạy model **sonnet**. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Làm cho eval đủ tin cậy để chứng minh hoặc bác bỏ cải tiến của Phase 1. Đồng thời chốt trọng số FTS bằng số đo.

**Architecture:** Không đổi pipeline chat. Gồm các việc: sửa temperature, thêm regex mốc ngày tương đối, mở rộng `answer_eval` (context/generation recall, split dev, nhiều file golden, bootstrap so sánh), soạn golden v2, thêm tham số `fts_weight` vào `retrieve` cùng mode `dense_rerank`, và hai lượt đo cần Kaggle.

**Tech Stack:** Python 3.12, uv, pytest, respx, psycopg, pyarrow (pipelines đã có).

**Spec:** `docs/superpowers/specs/2026-12-03-modular-rag-design.md` (§5.1, §5.2, §5.3b).

## Global Constraints

- `backend/` cấm `torch`, `transformers`, `sentence-transformers`, `langchain`, `langgraph`, `llama-index`. Không thêm dependency mới.
- Không dùng API Gemini/OpenAI/Claude để sinh câu trả lời. Claude **chỉ** được soạn golden v2 offline (Task 4).
- NFC mọi chuỗi đầu vào (`app.legal.normalize.nfc`). ID pháp lý chỉ qua `app.legal.ids.make_id/parse_id`.
- Không gọi mạng thật trong unit test (respx hoặc fake). Test DB dùng Docker `rag-pg` qua `bash scripts/test-db.sh`, **không** chạm Supabase thật.
- Chỉ báo số liệu trên split test, chỉnh trên dev.
- Copy và thông báo bằng tiếng Việt, identifier bằng tiếng Anh. Code tối giản: không thêm option hay abstraction "để sau". Shortcut có giới hạn thì ghi comment `shortcut: <giới hạn>, <khi nào nâng cấp>`.
- Nhánh `feat/modular-rag` (tạo từ `main` ở Task 1). Mỗi task một commit. **Không push** cho tới Phase 2.
- Bước `[USER]`: dừng lại, báo người dùng cần làm gì và lệnh nào. Không tự đoán credential hay URL.

## Lệnh kiểm tra chuẩn

```bash
cd backend && uv run pytest -q && uv run ruff check . && uv run ruff format --check . && uv run pyright
cd pipelines && uv run pytest -q && uv run ruff check . && uv run ruff format --check .
```

## Review Focus

1. **"1 năm sau khi nghỉ việc", "2 năm trước khi nghỉ hưu", "một năm sau đó"** không phải mốc ngày: phải trả `[today]`. Test ở Task 2.
2. **Mốc tuyệt đối và tương đối cùng xuất hiện** ("năm 2025 và năm sau"): mốc tuyệt đối thắng. Test ở Task 2.
3. **`generation_recall` khi không có gold nào trong context**: trả `None`, không chia cho 0. Test ở Task 3.
4. **Bootstrap với hai file có tập `id` khác nhau**: chỉ ghép các `id` chung, và in số câu ghép được. Test ở Task 3.
5. **Golden v2 trùng câu với v1, hoặc gold không phải ID hợp lệ**: bị `validate_v2` chặn. Test ở Task 4.

---

### Task 1: Câu trả lời tất định (`temperature: 0`)

**Đọc trước:** `backend/app/llm/gateway.py` (hàm `chat_stream`, khoảng dòng 125–161; `chat_once` dòng 102 đã có `"temperature": 0`), `backend/tests/llm/test_gateway.py` (dùng `URL`, `gw()` và `respx.mock`).

**Files:**
- Modify: `backend/app/llm/gateway.py`
- Test: `backend/tests/llm/test_gateway.py`

**Interfaces:** không đổi chữ ký.

- [x] **Step 0:** `git switch -c feat/modular-rag` (từ `main` mới nhất). Nếu working tree có `README.md`/`README.vi.md` đang sửa dở, **không** đụng tới, báo người dùng.
- [x] **Step 1: Viết test hỏng**

```python
@respx.mock
async def test_chat_stream_sends_temperature_zero():
    route = respx.post(f"{URL}/v1/chat/completions").respond(
        200,
        content=b'data: {"choices":[{"delta":{"content":"x"}}]}\n\ndata: [DONE]\n\n',
    )
    out = [d async for d in gw().chat_stream([{"role": "user", "content": "q"}])]
    assert out == ["x"]
    assert json.loads(route.calls[0].request.content)["temperature"] == 0
```

- [x] **Step 2:** `cd backend && uv run pytest tests/llm/test_gateway.py::test_chat_stream_sends_temperature_zero -q`. Kỳ vọng: FAIL với `KeyError: 'temperature'`.
- [x] **Step 3:** Trong `chat_stream`, thêm `"temperature": 0` vào dict `body`.
- [x] **Step 4:** Chạy lại test (PASS), sau đó chạy bộ lệnh kiểm tra chuẩn của backend (xanh).
- [x] **Step 5:** `git commit -am "fix(llm): deterministic answers (temperature 0)"`

---

### Task 2: Mốc ngày tương đối

**Đọc trước:** `backend/app/legal/dates.py` (toàn bộ, khoảng 60 dòng), `backend/tests/legal/test_dates.py`.

- Chuỗi được chuẩn hóa thành `n = strip_diacritics(nfc(q)).lower()`, nên regex viết **không dấu**: `nam sau`, `thang truoc`.
- Hàm trả về mức chính xác cao nhất: ngày đủ > tháng > năm. Không có mốc nào thì trả `[today]`.

**Files:**
- Modify: `backend/app/legal/dates.py`
- Test: `backend/tests/legal/test_dates.py`

**Interfaces:**
- Produces: `extract_as_ofs(q: str, today: date) -> list[date]` (chữ ký giữ nguyên). Cập nhật docstring cho đúng hành vi mới.

**Bảng hành vi** (theo spec §5.3b):

| Cụm (không dấu) | Kết quả |
|---|---|
| `nam sau`, `nam toi`, `sang nam`, `dau nam sau`, `dau nam toi` | `date(today.year + 1, 1, 1)` |
| `nam nay` | `today` |
| `nam ngoai`, `nam truoc` | `date(today.year - 1, 12, 31)` |
| `thang sau`, `thang toi` | ngày 1 của tháng kế tiếp (tháng 12 → 01/01 năm sau) |
| `thang truoc` | ngày cuối của tháng trước |

**Loại trừ:**
- (a) Đứng ngay trước cụm là số hoặc số đếm: `\d+`, `mot`, `hai`, `ba`, `bon`, `nam` (năm = 5), `sau` (sáu), `vai`, `may`, `nhieu`, `cac`.
- (b) Theo sau cụm là `khi` hoặc `do`. Ví dụ "năm sau khi…", "năm sau đó…", "năm trước khi…".

- [x] **Step 1: Viết test hỏng** (thêm vào `test_dates.py`)

```python
T = date(2026, 12, 3)

@pytest.mark.parametrize(
    "q,want",
    [
        ("Năm sau lương tối thiểu vùng là bao nhiêu?", [date(2027, 1, 1)]),
        ("nam toi luong toi thieu vung bao nhieu", [date(2027, 1, 1)]),
        ("Sang năm mức đóng BHXH thế nào?", [date(2027, 1, 1)]),
        ("Đầu năm sau có gì thay đổi?", [date(2027, 1, 1)]),
        ("Năm ngoái mức trợ cấp là bao nhiêu?", [date(2025, 12, 31)]),
        ("Năm trước quy định ra sao?", [date(2025, 12, 31)]),
        ("Năm nay lương vùng I bao nhiêu?", [T]),
        ("Tháng sau tôi nghỉ thì báo trước mấy ngày?", [date(2027, 1, 1)]),
        ("Tháng trước tôi bị trừ lương có đúng không?", [date(2026, 11, 30)]),
        ("Trong 1 năm sau khi nghỉ việc tôi có được hưởng gì?", [T]),
        ("2 năm trước khi nghỉ hưu có được nâng lương không?", [T]),
        ("Một năm sau đó công ty mới trả lương", [T]),
        ("Vài năm trước tôi có đóng BHXH", [T]),
        ("Năm 2025 và năm sau khác gì nhau?", [date(2025, 12, 31)]),
        ("Từ 1/1/2027 và tháng sau thì sao?", [date(2027, 1, 1)]),
    ],
)
def test_relative_as_of(q, want):
    assert extract_as_ofs(q, T) == want


def test_relative_month_rollover():
    assert extract_as_ofs("tháng sau", date(2026, 12, 15)) == [date(2027, 1, 1)]
    assert extract_as_ofs("tháng trước", date(2027, 3, 10)) == [date(2027, 2, 28)]
    assert extract_as_ofs("tháng trước", date(2028, 3, 10)) == [date(2028, 2, 29)]
```

- [x] **Step 2:** `uv run pytest tests/legal/test_dates.py -q`. Kỳ vọng: các ca tương đối FAIL, test cũ vẫn PASS.
- [x] **Step 3:** Cài đặt trong `dates.py`:
  1. Thêm một regex `_RELATIVE` có hai nhóm loại trừ: lookbehind cho (a), lookahead `(?!\s+(?:khi|do)\b)` cho (b). Lookbehind độ dài biến thiên không dùng được trong `re`, nên kiểm (a) bằng cách nhìn **từ ngay trước** match: lấy `n[:m.start()].split()[-1:]`.
  2. Viết hàm `_relative(n: str, today: date) -> list[date]`, trả về các mốc theo thứ tự xuất hiện, bỏ trùng.
  3. Trong `extract_as_ofs`, chỉ gọi `_relative` ở cuối, khi nhánh `_YEAR` không tìm thấy gì (`found` rỗng). Tức là mốc tuyệt đối luôn thắng.
  4. Cuối tháng tính bằng `date(y, m, 1) - timedelta(days=1)`.
- [x] **Step 4:** Chạy `uv run pytest tests/legal -q`, rồi `uv run pytest tests/api -q`, vì `build_plan` dùng `extract_as_of` cho lịch sử. Tất cả phải PASS.
- [x] **Step 5:** Chạy bộ lệnh kiểm tra chuẩn của backend, rồi `git commit -am "feat(dates): relative as_of (năm sau, tháng trước, ...)"`

---

### Task 3: Answer eval: context/generation recall, split dev, nhiều golden, bootstrap

**Đọc trước:** `pipelines/rag_pipelines/eval/answer_eval.py`:
- docstring đầu file mô tả schema JSON kết quả;
- `StreamResult` (khoảng dòng 262): `r.sources` là dict `sid -> "BLLD:D25"`, tức đúng các Điều đã đưa vào LLM;
- `score_item` (dòng 389), `aggregate` (dòng 447), `select_items` (dòng 485), `build_result` (dòng 531), `check_schema` (dòng 589), `main` (dòng 673).

Đọc thêm `pipelines/tests/test_answer_eval.py` để biết cách dựng `GoldItem`/`StreamResult` trong test. `GoldItem` có các trường `id, question, answer, gold, type, as_of, split, source_quote` (`golden_schema.py`).

**Files:**
- Modify: `pipelines/rag_pipelines/eval/answer_eval.py`
- Test: `pipelines/tests/test_answer_eval.py`
- Kiểm thêm: `frontend/scripts/` (`ANSWERS_SCHEMA_VERSION`). Nếu frontend kiểm phiên bản schema thì cập nhật cùng số, và chạy `cd frontend && pnpm test`.

**Interfaces:**
- Produces:
  - Mỗi row trong `items` có thêm `context_ids: list[str]` (các giá trị của `r.sources` theo thứ tự S1..Sn, bỏ trùng), `context_recall: float | None`, `generation_recall: float | None`.
  - `aggregate` và `per_type` có thêm `context_recall`, `generation_recall` (trung bình bỏ qua `None`, giống các chỉ số khác).
  - `select_items(golden, split)` nhận `"dev"` hoặc `"test"`.
  - CLI: `--golden` nhận nhiều file (`nargs="+"`), nối lại và kiểm không trùng `id`. `--split {dev,test}`.
  - `def bootstrap_diff(a_rows: list[dict], b_rows: list[dict], metric: str, n: int = 1000, seed: int = 0) -> tuple[float, float, float, int]`: trả về (mean(b−a), lo 2,5%, hi 97,5%, số cặp). Chỉ ghép các `id` có ở cả hai bên và có `metric` khác `None` ở cả hai. Dùng `random.Random(seed)`.
  - CLI chế độ so sánh: `python -m rag_pipelines.eval.answer_eval --compare A.json B.json [--markdown out.md]`. Khi có `--compare` thì không chạy eval, chỉ in bảng markdown. Cột gồm: metric, nhóm (`all` + từng type), n cặp, A, B, Δ, CI95. Metric gồm `citation_recall`, `citation_precision`, `context_recall`, `generation_recall`, `numeric_match`, `refusal_correct`.
  - `schema_version` tăng 1. `check_schema` chấp nhận row có hoặc không có 3 trường mới, để file cũ vẫn đọc được khi `--compare`.

**Định nghĩa:**
- `gold` = các Điều gold (đã có trong `score_item`).
- `ctx` = `set(context_ids)`.
- `cited` = `{r.sources[s] for s in correct}`.
- `context_recall` = `|gold ∩ ctx| / |gold|`, bằng None nếu không có gold.
- `generation_recall` = `|gold ∩ cited| / |gold ∩ ctx|`, bằng None nếu `gold ∩ ctx` rỗng.
- Row bị lỗi (`status=failed`): cả hai chỉ số là None.

- [x] **Step 1: Viết test hỏng**

```python
def _item(gold, t="multi_hop", split="test", id="q1"):
    return GoldItem(id=id, question="?", answer="", gold=gold, type=t,
                    as_of="2026-12-03", split=split, source_quote="")

def _res(sources, text):
    return StreamResult(mode="rag", llm="online", sources=sources, text=text,
                        finished=True, ttft_s=1.0, total_s=2.0)

def test_context_and_generation_recall():
    row = score_item(_item(["BLLD:D35", "ND145-2020:D12"]),
                     _res({"S1": "BLLD:D35", "S2": "ND145-2020:D12"}, "Theo [S1]."))
    assert row["context_ids"] == ["BLLD:D35", "ND145-2020:D12"]
    assert row["context_recall"] == 1.0
    assert row["generation_recall"] == 0.5

def test_generation_recall_none_when_gold_not_in_context():
    row = score_item(_item(["BLLD:D35"]), _res({"S1": "BLLD:D1"}, "Theo [S1]."))
    assert row["context_recall"] == 0.0 and row["generation_recall"] is None

def test_bootstrap_diff_detects_shift_and_pairs_by_id():
    a = [{"id": str(i), "citation_recall": 0.5} for i in range(40)]
    b = [{"id": str(i), "citation_recall": 1.0} for i in range(1, 41)]
    mean, lo, hi, n = bootstrap_diff(a, b, "citation_recall")
    assert n == 39 and mean == pytest.approx(0.5) and lo > 0

def test_bootstrap_diff_zero_when_equal():
    a = [{"id": str(i), "citation_recall": float(i % 2)} for i in range(30)]
    mean, lo, hi, n = bootstrap_diff(a, a, "citation_recall")
    assert mean == 0 and lo == 0 and hi == 0

def test_select_items_dev():
    g = [_item(["BLLD:D1"], split="dev", id="a"), _item(["BLLD:D1"], id="b")]
    assert [i.id for i in select_items(g, "dev")] == ["a"]
```

  Điều chỉnh tham số `StreamResult(...)` cho khớp dataclass thật nếu có trường bắt buộc khác.
- [x] **Step 2:** `cd pipelines && uv run pytest tests/test_answer_eval.py -q`. Kỳ vọng: FAIL (`KeyError context_ids`, `NameError bootstrap_diff`, `ValueError` split dev).
- [x] **Step 3:** Cài đặt theo Interfaces và Định nghĩa. Docstring đầu file cập nhật schema (thêm 3 trường, `schema_version` mới).
- [x] **Step 4:** Thêm một test CLI: tạo hai file JSON nhỏ hợp lệ trong `tmp_path`, gọi `main(["--compare", a, b, "--markdown", out])`. Kỳ vọng exit 0, file markdown có dòng `citation_recall | all`.
- [x] **Step 5:** Chạy `uv run pytest -q` toàn pipelines và bộ lệnh kiểm tra chuẩn.
- [x] **Step 6:** `git commit -am "feat(eval): context/generation recall, dev split, multi-golden, paired bootstrap"`

---

### Task 4: Golden v2 (60 câu multi_hop/compare)

**Đọc trước:**
- `pipelines/rag_pipelines/eval/golden_schema.py`: `load_golden`, `valid_ids`, `syllable_jaccard`, `MAX_JACCARD`, và `validate_set`. **Không** dùng `validate_set` cho v2, vì nó ép quota của v1: 120 câu, dev/test 40/80.
- `eval/golden/v1.jsonl`: xem 3 câu `multi_hop` mẫu để thấy văn phong.
- `eval/index/v1.articles.parquet`, `v1.legal_refs.parquet`, `v1.legal_docs.parquet`: đọc schema cột bằng `pyarrow.parquet.read_schema`.
- `docs/corpus/legal_docs.yaml`: hiệu lực từng văn bản.

**Files:**
- Create: `pipelines/rag_pipelines/eval/pair_candidates.py`, `eval/golden/v2.jsonl`
- Modify: `pipelines/rag_pipelines/eval/golden_schema.py` (thêm `validate_v2`)
- Test: `pipelines/tests/test_pair_candidates.py`, `pipelines/tests/test_golden_schema.py`

**Interfaces:**
- Produces:
  - `def pair_candidates(index_dir: Path, version: int = 1) -> list[dict]`: đọc 3 parquet, trả mỗi cạnh `legal_refs` ở cấp Điều dưới dạng `{"src": "<code>:D<n>", "dst": "<code>:D<n>", "rel": str, "src_title", "src_text", "dst_title", "dst_text"}`.
    - Bỏ cạnh tự trỏ (src == dst) và cạnh trùng (theo cặp src, dst).
    - Chỉ giữ cạnh mà hai đầu cùng có trong articles.
    - Cạnh `rel == "details"` xếp trước.
    - `src` cấp Điều lấy bằng `parse_id` rồi `make_id(code, art)`.
  - CLI `python -m rag_pipelines.eval.pair_candidates --index ../eval/index --out ../eval/cache/pairs_v1.jsonl`.
  - `def validate_v2(items: list[GoldItem], v1: list[GoldItem], ids=None) -> list[str]`: kiểm gold ∈ `valid_ids()`, jaccard ≤ `MAX_JACCARD`, không trùng `question_key` với v1 hay trong nội bộ v2, `id` khớp `^m\d{3}$`, và số lượng: tổng 60, `multi_hop` 40, `compare` 20, dev 20 (multi_hop 13, compare 7), test 40 (multi_hop 27, compare 13).
  - `eval/golden/v2.jsonl`: cùng schema với v1.

- [x] **Step 1: Viết test hỏng cho `pair_candidates`**
  - Dùng fixture parquet nhỏ tự tạo trong `tmp_path` bằng `pyarrow`: 3 articles, 3 refs, trong đó 1 cạnh trùng và 1 cạnh trỏ ra Điều không tồn tại.
  - Kỳ vọng: còn 1 cặp hợp lệ, `rel="details"` đứng đầu.
- [x] **Step 2:** `cd pipelines && uv run pytest tests/test_pair_candidates.py -q`. Kỳ vọng: FAIL (module chưa có).
- [x] **Step 3:** Cài đặt `pair_candidates.py`. Cắt `src_text`/`dst_text` ở 1.500 ký tự để vừa prompt soạn câu. Chạy CLI, kỳ vọng in số cặp ≥ 60.
- [x] **Step 4: Viết test hỏng cho `validate_v2`**
  - `validate_v2([], v1)` phải báo lỗi tổng số.
  - Một item có `question` trùng `question_key` với một câu v1 phải báo lỗi trùng.
  - Một gold ngoài `ids` phải báo lỗi `unknown gold id`.
  - Truyền `ids=frozenset({...})` để test không phải parse corpus.
- [x] **Step 5:** Cài đặt `validate_v2`, chạy test, kỳ vọng PASS.
- [x] **Step 6: Soạn câu hỏi.** Controller dispatch **một** subagent soạn (sonnet), đầu vào là `eval/cache/pairs_v1.jsonl`. Hướng dẫn cho subagent:
  - Chọn 40 cặp cho `multi_hop`: câu trả lời cần **cả hai** Điều, ưu tiên cặp Luật ↔ Nghị định hướng dẫn. Chọn 20 cặp cho `compare`: so sánh hai trường hợp, có thể trong cùng một Điều hoặc hai Điều.
  - Câu hỏi viết bằng lời người lao động bình thường, **không nêu số Điều hay số hiệu văn bản**, không chép nguyên văn (jaccard với `source_quote` ≤ 0,6).
  - `answer` ngắn, nêu số liệu chính xác nếu văn bản có. `gold` là ID cấp Điều. `source_quote` là đoạn nguyên văn ngắn từ văn bản.
  - `as_of` = `2026-12-03` trừ khi câu nêu mốc khác. Mỗi Điều trong gold phải có hiệu lực tại `as_of`.
  - Split: dev 20 (multi_hop 13, compare 7), test 40 (27, 13). Chia ngẫu nhiên có seed, không chọn câu dễ vào test.
  - Ghi ra `eval/golden/v2.jsonl`, `id` từ `m001`.
- [x] **Step 7: Kiểm chéo.** Controller dispatch **một subagent khác** (sonnet, không thấy lập luận của subagent soạn). Với từng câu, subagent này đọc `gold` + văn bản gốc (`pairs_v1.jsonl` hoặc `articles.parquet`) và trả lời ba câu hỏi:
  - (1) Câu hỏi có thật sự cần đủ các Điều gold không?
  - (2) `answer` có khớp văn bản không?
  - (3) Câu hỏi có lộ số Điều không?

  Câu sai thì sửa; không sửa được thì thay bằng câu mới từ cặp khác. Ghi biên bản vào `eval/golden/v2_review.md` (bảng id | kết luận | sửa gì).
- [x] **Step 8:** Thêm test `test_v2_file_is_valid`: `validate_v2(load_golden(V2), load_golden(V1)) == []` (gọi `valid_ids()` thật, giống test v1 hiện có). Chạy `uv run pytest tests/test_golden_schema.py -q`, kỳ vọng PASS.
- [x] **Step 9:** `git add` các file mới cùng `eval/golden/v2.jsonl` và `v2_review.md` (không add `eval/cache/pairs_v1.jsonl`), rồi `git commit -m "feat(eval): golden v2 (60 multi_hop/compare) + pair candidates"`
- [x] **Step 10 `[USER]`:** Báo người dùng bật Kaggle và đặt `LLM_BASE_URL`, `LLM_API_KEY`. Sau đó chạy:
  `cd pipelines && uv run python -m rag_pipelines.eval.retrieval_eval --index ../eval/index/v1.parquet --golden ../eval/golden/v2.jsonl --refresh-cache --modes dense --split dev`
  Kỳ vọng: file `.npy` mới trong `eval/cache/`. Commit cache: `git commit -m "eval: embedding cache for golden v2"`.

---

### Task 5: Tham số `fts_weight` và mode `dense_rerank`

**Đọc trước:**
- `backend/app/retrieval/search.py`: `_hybrid` (dòng 63), `retrieve` (dòng 115).
- `supabase/migrations/20261201000100_hybrid_search.sql`: tham số thứ 7 là `full_text_weight`, thứ 8 là `semantic_weight`.
- `pipelines/rag_pipelines/eval/retrieval_eval.py`: `_dense` (dòng 208) đã truyền `0, 1`; `search` (dòng 227); `main` (dòng 292).
- `backend/tests/retrieval/test_search.py`: dùng DB thật `rag-pg` với dữ liệu seed và `emb(seed)`.

**Files:**
- Modify: `backend/app/retrieval/search.py`, `pipelines/rag_pipelines/eval/retrieval_eval.py`
- Test: `backend/tests/retrieval/test_search.py`, `pipelines/tests/test_retrieval_eval.py`

**Interfaces:**
- Produces:
  - `FTS_WEIGHT: float = 1.0` (hằng mô-đun trong `search.py`; Task 7 sẽ đặt giá trị cuối).
  - `async def _hybrid(conn, question, as_of, index_version, vec, fts_weight: float = FTS_WEIGHT)`: SQL thành `hybrid_search(%s::text, %s::text, %s::halfvec, %s, %s::date, %s, %s, 1)`.
  - `retrieve(..., fts_weight: float = FTS_WEIGHT)`: truyền xuống `_hybrid`. Offline (`vec is None`) **vẫn** dùng `fts_weight` truyền vào, nhưng mặc định `FTS_WEIGHT`.

  > Cẩn thận: nếu `FTS_WEIGHT` = 0 mà offline thì kết quả sẽ rỗng. Vì vậy trong `retrieve`, khi `vec is None` thì luôn dùng `1.0`. Có test kèm.

  - `retrieval_eval`: mode mới `dense_rerank` gọi `retrieve(..., online=True, fts_weight=0.0)`. Cờ `--fts-weight FLOAT` (mặc định `None` = dùng `FTS_WEIGHT`) áp cho mode `hybrid` và `hybrid_rerank`.

- [x] **Step 1: Viết test hỏng (backend)**
  - `test_fts_weight_zero_matches_dense_order`: seed 3 chunk như file hiện có, query có từ khớp FTS với chunk B nhưng embedding gần chunk A nhất. Với `retrieve(..., fts_weight=0.0)` qua một fake gateway online (rerank trả điểm bằng nhau), kỳ vọng A đứng đầu.
  - `test_offline_ignores_zero_weight`: gọi `retrieve(..., online=False, fts_weight=0.0)` với query khớp FTS, kỳ vọng kết quả khác rỗng.

  Fake gateway: tạo subclass nhỏ của `Gateway` override `embed`/`rerank`, giống cách `retrieval_eval.py` override.
- [x] **Step 2:** `cd backend && uv run pytest tests/retrieval/test_search.py -q`. Kỳ vọng: FAIL (`TypeError` unexpected kwarg).
- [x] **Step 3:** Cài đặt phần backend.
- [x] **Step 4: Viết test hỏng (pipelines):** `search(conn, it, "dense_rerank", vec, gw, 1)` gọi `retrieve` với `fts_weight=0.0`. Dùng `monkeypatch` thay `retrieval_eval.retrieve` bằng hàm ghi lại kwargs. Chạy, kỳ vọng FAIL.
- [x] **Step 5:** Cài đặt phần pipelines. Thêm `dense_rerank` vào danh sách mode hợp lệ, và vào ghi chú "trả tối đa 6 Điều cha" trong `markdown()` giống `hybrid_rerank`.
- [x] **Step 6:** Chạy bộ lệnh kiểm tra chuẩn cho cả hai project. Kiểm `.github/workflows/eval-retrieval.yml`: gate dùng `--modes fts,dense,hybrid` (offline), nên không bị ảnh hưởng. Ghi nhận điều đó trong commit message.
- [x] **Step 7:** `git commit -am "feat(retrieval): fts_weight param + dense_rerank eval mode"`

---

### Task 6: Spike ép JSON trên llama-server `[USER Kaggle]`

**Đọc trước:**
- `kaggle/build_notebook.py`: cờ `llama-server` (`--jinja --reasoning-budget 0`, `-np 2`).
- `kaggle/gateway.py`: route `/v1/chat/completions` chuyển nguyên body.
- `scripts/smoke_llm.py`: cách gọi gateway bằng `LLM_BASE_URL`/`LLM_API_KEY`.

**Files:**
- Create: `scripts/spike_json.py` (script tạm, xóa ở Step 5)
- Modify: `docs/spikes.md`

**Schema dùng để thử** (đây chính là `PLAN_SCHEMA` của Phase 1):

```json
{"type": "object", "additionalProperties": false,
 "required": ["standalone", "legal_query", "sub_questions"],
 "properties": {
   "standalone": {"type": "string", "maxLength": 300},
   "legal_query": {"type": "string", "maxLength": 300},
   "sub_questions": {"type": "array", "minItems": 1, "maxItems": 3,
                      "items": {"type": "string", "maxLength": 200}}}}
```

- [x] **Step 1 `[USER]`:** Báo người dùng bật notebook Kaggle `serve`, rồi `export LLM_BASE_URL=… LLM_API_KEY=…` trong shell. Chờ người dùng xác nhận.
- [x] **Step 2:** Viết `scripts/spike_json.py`. Script gửi 5 câu hỏi mẫu, gồm 2 câu một ý, 2 câu multi_hop từ golden v2 dev, 1 câu injection, mỗi câu thử 3 biến thể body (`stream: false`, `temperature: 0`, `max_tokens: 256`):
  - **V1:** `"response_format": {"type": "json_schema", "json_schema": {"name": "plan", "schema": SCHEMA}}`
  - **V2:** `"response_format": {"type": "json_object", "schema": SCHEMA}`
  - **V3:** `"json_schema": SCHEMA` (top-level)

  In ra cho từng lần: JSON có parse được không, có đủ key không, `len(sub_questions)`, độ trễ (ms).
- [x] **Step 3:** Chạy `uv run --project pipelines python scripts/spike_json.py`. Chọn biến thể đầu tiên đạt 5/5 hợp lệ. Nếu không biến thể nào đạt, thử `"grammar"` (GBNF sinh tay cho schema trên). Nếu vẫn không đạt, dừng và báo người dùng.
- [x] **Step 4:** Ghi vào `docs/spikes.md`, mục "JSON có ràng buộc với llama-server + Qwen3-8B (2026-12-xx)". Nội dung gồm: biến thể được chọn (đúng key body), bảng kết quả 3 biến thể × 5 câu, độ trễ p50, và nhận xét chất lượng tách câu.
- [x] **Step 5:** Xóa `scripts/spike_json.py`, rồi `git commit -am "docs(spikes): structured JSON on llama-server"`

---

### Task 7: Đo FTS và baseline `[USER Kaggle]`

**Đọc trước:** `docs/runbook-eval.md`, `eval/results/ABLATION.md`. Lệnh chạy backend local và answer eval xem trong runbook. `EVAL_BASE_URL` trỏ backend local `http://127.0.0.1:8000`.

**Files:**
- Modify: `eval/results/ABLATION.md`, `backend/app/retrieval/search.py` (giá trị `FTS_WEIGHT`)
- Create: `eval/results/retrieval_fts_dev.md`, `eval/results/retrieval_fts_test.md`, `eval/results/answers_baseline_t0_*.json`

- [x] **Step 1 `[USER]`:** Báo người dùng bật Kaggle (nếu đã tắt sau Task 6) và đặt env. Chờ xác nhận.
- [x] **Step 2:** Retrieval trên dev, chạy riêng cho từng file golden v1 và v2, cùng `--split dev`:
  - `--modes dense,dense_rerank,hybrid_rerank --fts-weight 1`
  - `--modes hybrid_rerank --fts-weight 0.1`

  Lưu markdown vào `eval/results/retrieval_fts_dev.md`.
- [x] **Step 3: Chọn `FTS_WEIGHT`** theo spec §5.2: cấu hình (`dense_rerank` ≡ 0; `hybrid_rerank` với 0,1 hoặc 1) có hit@1 dev cao nhất (gộp v1 + v2 theo số câu), và recall@5 không thấp hơn cấu hình hiện tại (weight 1) quá 0,01. Nếu bằng nhau thì chọn weight lớn hơn (thay đổi ít hơn).
- [x] **Step 4:** Đặt `FTS_WEIGHT` trong `search.py`. Chạy test **một lần** với cấu hình đã chọn và cấu hình cũ để báo cáo. Lưu `retrieval_fts_test.md`. Chạy bộ lệnh kiểm tra chuẩn của backend.
- [x] **Step 5:** Chạy backend local (`cd backend && uv run fastapi dev app/main.py`) với `FTS_WEIGHT` mới và `PROMPT_VERSION` hiện tại. Chạy `answer_eval`:
  - `--golden ../eval/golden/v1.jsonl ../eval/golden/v2.jsonl --split dev --label baseline_t0_dev_r1`
  - lặp lại với `--label baseline_t0_dev_r2` (đo nhiễu)
  - `--split test --label baseline_t0_test`

  Lưu JSON vào `eval/results/`.
- [x] **Step 6:** `answer_eval --compare` giữa `r1` và `r2`. Nếu Δ citation_recall tổng > 0,05, ghi cảnh báo "còn nhiễu do `-np 2`" vào `ABLATION.md`. **Không** sửa notebook.
- [x] **Step 7:** Thêm mục "Phase 0 (2026-12-xx)" vào `ABLATION.md`. Nội dung gồm:
  - bảng FTS dev/test;
  - `FTS_WEIGHT` đã chọn và lý do;
  - baseline temp 0 trên test: citation_precision/recall, context_recall, generation_recall theo `multi_hop`, `compare`, `single`;
  - nhiễu r1 so với r2;
  - **kết luận một câu:** lỗi multi_hop chủ yếu do truy hồi (context_recall thấp) hay do sinh (generation_recall thấp).
- [x] **Step 8:** `git add` các file trên, rồi `git commit -m "eval: phase 0 measurements (FTS weight, temp-0 baseline)"`. Báo người dùng có thể tắt Kaggle.

## Kết thúc Phase 0

Controller báo người dùng ba thứ: `FTS_WEIGHT` đã chọn, kết luận truy hồi hay sinh, và cách ép JSON. Phase 1 dùng cả ba.
