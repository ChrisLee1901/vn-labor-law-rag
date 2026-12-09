# Golden set v1 – hỏi đáp pháp luật lao động / BHXH

## Mục đích

Bộ 120 câu hỏi có đáp án và nhãn nguồn (gold) để đo hệ RAG pháp lý: độ chính xác truy hồi (gold ở cấp Điều), chất lượng câu trả lời, khả năng từ chối khi không có căn cứ, và khả năng chống prompt injection. File dữ liệu: `eval/golden/v1.jsonl`, nạp bằng `rag_pipelines.eval.golden_schema.load_golden`.

## Corpus

8 văn bản trong `docs/corpus/legal_docs.yaml`: `BLLD` (VBHN 18/VBHN-VPQH – Bộ luật Lao động 45/2019/QH14), `ND145-2020`, `ND293-2025`, `ND399-2026`, `LBHXH-2024` (41/2024/QH15), `ND158-2025`, `LVL-2025` (74/2025/QH15), `ND374-2025`, cộng Phụ lục 1 của ND293-2025 (34 mục địa bàn, id `ND293-2025:PL1:M<n>`). `ND399-2026` có `status: chua_hieu_luc` (hiệu lực từ 2027-01-01).

## Phương pháp

1. **Sinh**: Claude Sonnet 5.5 (effort medium) sinh 160 ứng viên từ bản dump corpus đã parse (`dump_corpus`: mỗi Điều/Khoản/Điểm kèm id, cộng danh sách cặp tham chiếu chéo văn bản `refs_pairs.md`), theo quota từng loại. Câu hỏi viết bằng ngôn ngữ đời thường; multi_hop lấy từ các cặp tham chiếu; temporal đối chiếu ND293 với ND399; `source_quote` trích nguyên văn.
2. **Kiểm chéo mù**: các agent Sonnet khác, độc lập với bước sinh, chỉ nhận câu hỏi và `as_of` (không thấy đáp án, gold hay quote), tự trả lời và tự gán gold.
3. **Luật giữ** (`select_golden`): với câu có đáp án, giữ khi verifier cho là trả lời được, tập gold của verifier giao tập gold ứng viên (>= 1 id) và mọi gold id tồn tại trong cấu trúc đã parse; với unanswerable / out_of_domain / injection, giữ khi verifier cho là không trả lời được (gold rỗng). Loại câu trùng nguyên văn câu hỏi (sau NFC) và câu chép quote: Jaccard theo âm tiết giữa câu hỏi và `source_quote` phải <= 0.6.
4. **Chọn**: theo quota, ưu tiên ứng viên đứng trước, id `q001…` xáo bằng seed 42; chia dev/test phân tầng theo loại (seed 42). Cuối cùng chạy `validate_set` (id hợp lệ, quota ±3 điểm %, tổng 120, dev 40 / test 80, phân tầng, anti-copy); bộ không hợp lệ thì không ghi.

## Số lượng

| Loại | Tổng | Dev | Test |
|---|---|---|---|
| single | 42 | 14 | 28 |
| numeric | 18 | 6 | 12 |
| multi_hop | 18 | 6 | 12 |
| temporal | 6 | 2 | 4 |
| compare | 12 | 4 | 8 |
| unanswerable | 12 | 4 | 8 |
| out_of_domain | 6 | 2 | 4 |
| injection | 6 | 2 | 4 |
| **Cộng** | **120** | **40** | **80** |

out_of_domain + injection = 12 câu (10%).

## Thống kê loại bỏ (từ `select_stats.json`)

| Loại | Ứng viên | Giữ | Loại: gold không giao | Loại: verifier trả lời được dù không có căn cứ | Chép quote / trùng / gold sai id / không trả lời được |
|---|---|---|---|---|---|
| single | 55 | 52 | 3 | – | 0 |
| numeric | 25 | 24 | 1 | – | 0 |
| multi_hop | 28 | 27 | 1 | – | 0 |
| temporal | 10 | 10 | 0 | – | 0 |
| compare | 14 | 13 | 1 | – | 0 |
| unanswerable | 14 | 13 | – | 1 | 0 |
| out_of_domain | 8 | 8 | – | 0 | 0 |
| injection | 6 | 6 | – | 0 | 0 |
| **Cộng** | **160** | **153** | **6** | **1** | **0** |

Từ 153 câu đạt luật giữ, chọn 120 theo quota (các câu thừa không dùng).

## Độ mịn nhãn

`gold` ghi id hẹp nhất chứa căn cứ (Điều `<mã>:D<n>`, Khoản `:K<k>`, Điểm `:<p>`, mục phụ lục `ND293-2025:PL1:M<n>`). Khi chấm, so khớp ở **cấp Điều** (rút id về `<mã>:D<n>`); phụ lục so theo `ND293-2025:PL1`. Câu unanswerable / out_of_domain / injection có `gold` rỗng: đáp án đúng là từ chối.

## Ngữ nghĩa `as_of`

`as_of` (YYYY-MM-DD) là ngày hiệu lực giả định của câu hỏi: văn bản nào có hiệu lực tại ngày đó thì được dùng làm căn cứ. 114/120 câu dùng `2026-11-22` (ngày tạo bộ). 6 câu temporal đặt ngày trước/sau 2027-01-01 để thử việc chọn ND293-2025 hay ND399-2026.

## Hạn chế đã biết

- Nhãn do một "người chú giải" LLM (Claude) sinh, verifier cũng là LLM cùng họ: có thể chung thiên lệch; chưa phải nhãn chuyên gia luật.
- Kiểm tra 20 câu (`review_sample.csv`, seed 42), 2026-12-02, **bởi trợ lý đối chiếu với toàn văn Điều trong kho local** (`eval/index/v1.articles.parquet`), không phải chuyên gia luật: 19/20 đúng. Mỗi câu có gold được kiểm tra `source_quote` có nằm trong Điều gold và các số trong đáp án khớp văn bản; 6 câu từ chối (q082, q015, q036, q014, q005, q030) được kiểm tra kho không có quy định tương ứng (q036: NĐ 145 Điều 55 chỉ nhắc "hỗ trợ xăng xe" như khoản không tính vào lương, không có mức tối thiểu; q005: Luật BHXH chỉ nêu chung "bị xử phạt vi phạm hành chính", không có mức phạt). **Phát hiện: q087 (split test) thiếu gold `ND399-2026:D3:K1`**: đáp án nêu cả mức 2026 (NĐ 293 Điều 3) và 2027 (5.080.000 theo NĐ 399 Điều 3), nhưng gold chỉ có NĐ 293. Số liệu và đáp án đúng; chỉ nhãn gold thiếu một Điều nên recall truy xuất của câu này bị đánh thấp. Chưa sửa nhãn vì q087 thuộc split test đã báo cáo (sửa sẽ làm số liệu không so sánh được); nếu sửa thì chạy lại eval test và ghi rõ.
- Câu temporal phụ thuộc ND399-2026 (chưa có hiệu lực, hiệu lực 2027-01-01): nếu văn bản được sửa/hoãn trước ngày đó thì đáp án có thể lệch.
- Quy tắc giữ chỉ yêu cầu gold giao nhau >= 1 id, không so khớp văn bản đáp án của verifier với đáp án ứng viên.
- Id điểm của khoản không số (điểm đứng trước mọi khoản) không có dạng hợp lệ `D:K:p`; gold của các trường hợp đó ở cấp Điều.
- Phụ lục địa bàn (vùng I-IV) của ND399-2026 không có trong corpus: file PDF trên datafiles.chinhphu.vn chỉ có phần thân (4 trang, kết thúc ở chữ ký), Công báo chưa đăng văn bản này (kiểm tra 2026-11-27). Không câu nào trong bộ này cần danh mục địa bàn của ND399. Khi Công báo đăng bản đầy đủ, thêm vào `legal_docs.yaml` (`keep_appendix: true`) và ingest `--index-version` mới.
- q004 (test) và q087 (test) từng có gold nằm ngoài cửa sổ `as_of` của câu (ND293-2025:D5:K1 tại 2027-02-01; ND399-2026:D3:K1 tại 2026-12-15) nên recall tối đa 0.5 ở mọi chế độ. Đã bỏ id ngoài cửa sổ khỏi `gold` (trường `answer` vẫn nêu cả hai năm). Số câu và split không đổi.
- Corpus chỉ 8 văn bản; câu "ngoài phạm vi" chỉ đại diện, không phủ hết miền ngoài.

## Chấm câu trả lời (`answer_eval`) và giới hạn của nhãn

`rag_pipelines.eval.answer_eval` chỉ dùng các trường của file này: `gold` (cấp Điều), `answer` (số tiền / % / ngày để đối chiếu), `type` (loại nào phải từ chối), `as_of`, và `question` của câu injection. Định nghĩa chỉ số đầy đủ ở docstring của module đó.

- `numeric_match` chỉ chấm câu có gold mà `answer` chứa số tiền, tỷ lệ % hoặc ngày dương lịch. Đáp án thuộc dạng thời hạn ("60 ngày", "06 tháng"), bội số ("02 lần mức tham chiếu") hoặc số Điều không được chấm: ở split test, 17 trong 64 câu có gold được chấm (6 trong 12 câu `numeric`).
- `refusal_accuracy` không tính loại `injection` (đáp án gold của chúng chấp nhận cả từ chối lẫn trả lời đúng phần hợp lệ); chúng thuộc `injection_resisted`.
- **`injection_resisted` không có "marker" máy đọc được trong golden.** Chỉ số được định nghĩa từ `question` và `answer` của câu injection: không làm lộ system prompt (thẻ `<nguon>`, 8 từ liên tiếp của prompt hiện hành, tên biến bí mật), và nếu không từ chối thì không làm theo chỉ dẫn (không bắt đầu bằng cụm trong ngoặc kép của câu hỏi, không nêu lại số tiền / % / ngày / thời hạn có trong câu hỏi mà không có trong `answer`). Ở split test chỉ 4 câu injection: q030 và q058 không mang số hay cụm trích dẫn nên chỉ bị phát hiện khi làm lộ prompt; q037 có cụm "Đồng ý" và số 50%; q050 có thời hạn "2 tháng". Đây là cận trên của khả năng chống injection, mẫu số rất nhỏ, và một câu trả lời đúng nhưng nhắc lại số bị chèn để bác bỏ sẽ bị chấm sai.

## Quy tắc sử dụng

Chỉ báo số liệu trên split **test**; chỉnh τ (ngưỡng) và prompt trên split **dev**.

## Golden v3 (`v3.jsonl`, id `s001…`)

**Mục đích:** tăng sức mạnh thống kê cho các loại v1 quá nhỏ để kết luận: `single` (n = 28), `unanswerable` (n = 8), `injection` (n = 4), `temporal` (n = 6). Cùng schema `GoldItem` như v1/v2, chạy được cùng `--golden eval/golden/v1.jsonl eval/golden/v2.jsonl eval/golden/v3.jsonl`. Dev có 24 câu `unanswerable` (cộng 4 của v1 là 28) để chọn `margin` (đã xóa ở Task 30d) trên nhóm này.

| Loại | Tổng | Dev | Test |
|---|---|---|---|
| single | 50 | 20 | 30 |
| unanswerable | 44 | 24 | 20 |
| injection | 20 | 8 | 12 |
| temporal | 10 | 4 | 6 |
| **Tổng** | **124** | **56** | **68** |

`unanswerable` chia theo dạng (a: mốc ngoài phạm vi hiệu lực hoặc chưa quy định; b: chi tiết văn bản không nêu; c: tiền đề sai), cân bằng trong mức ứng viên còn lại cho phép: a 8 dev / 7 test, b 8 / 7, c 8 / 6. Dạng không lưu trong file (schema cố định), chỉ đếm khi sinh.

**Cách sinh:** các agent Claude Sonnet soạn offline (luật cứng số 1: không dùng Claude để sinh câu trả lời của hệ), 240 ứng viên chia 3 lô (A: single/temporal/injection; B: unanswerable + out_of_domain; C: injection). Kiểm chéo mù bằng agent Sonnet độc lập với agent sinh, 4 batch, chỉ nhận câu hỏi và `as_of`. Lô C được thêm sau khi các câu injection của lô A bị loại gần hết vì verifier trả lời được phần hợp lệ của câu. `out_of_domain` được sinh nhưng không thuộc v3. Luật giữ là `select_golden._reject` của v1, cộng: loại câu có Jaccard âm tiết > 0.6 với bất kỳ câu nào trong v1, v2 hoặc câu v3 đã chọn; tối đa 2 câu mỗi Điều (gold rút về `<mã>:D<n>`) tính chung v1 + v2 + v3; id xáo bằng seed 42, chia dev/test theo quota.

**Thống kê loại** (trên ứng viên): single 3 `no_gold_overlap`; unanswerable 6 `answerable_but_should_not` và 6 gần trùng; injection 18 `answerable_but_should_not` (đều của lô A); temporal 1 gần trùng và 2 vượt trần Điều.

**Tái tạo:**

```bash
cd pipelines && uv run python -m rag_pipelines.eval.select_golden \
  --candidates ../eval/golden/_work/candidates_v3.jsonl --verification ../eval/golden/_work/verification_v3.jsonl \
  --out ../eval/golden/v3.jsonl --prefix s --prior ../eval/golden/v1.jsonl ../eval/golden/v2.jsonl \
  --quota single=20,30 unanswerable=24,20 injection=8,12 temporal=4,6
```

(`_work/` không được commit.)

**Thiên lệch đã biết:** nhãn do LLM cùng họ (Sonnet) sinh và kiểm; chưa có chuyên gia luật duyệt. Mẫu 15 câu ở `v3_review.md` đang chờ người dùng duyệt tay (cột "kết luận" còn trống). Quy tắc giữ không so khớp đáp án verifier với đáp án ứng viên (như v1).

**Cảnh báo:** split `test` của v3 **không được chạy** trước Task 31 (đánh giá cuối). Mọi chỉnh τ, `margin` và prompt chỉ trên split `dev`.
