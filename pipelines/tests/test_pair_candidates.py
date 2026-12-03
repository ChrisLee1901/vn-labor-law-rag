import pyarrow as pa
import pyarrow.parquet as pq

from rag_pipelines.eval.pair_candidates import pair_candidates


def test_pair_candidates_filters_and_orders(tmp_path):
    arts = [("X:D1", "Một"), ("X:D2", "Hai"), ("Y:D3", "Ba")]
    pq.write_table(
        pa.table(
            {
                "index_version": [1] * 3,
                "id": [a for a, _ in arts],
                "doc_code": ["X", "X", "Y"],
                "number": [1, 2, 3],
                "suffix": [None] * 3,
                "title": [t for _, t in arts],
                "chapter": [None] * 3,
                "content": ["nd1", "nd2", "nd3"],
                "kind": ["dieu"] * 3,
            }
        ),
        tmp_path / "v1.articles.parquet",
    )
    ref = lambda s, c, a, r: (s, c, a, r)  # noqa: E731
    refs = [
        ref("X:D1:K1", "Y", 3, "cites"),
        ref("X:D1:K2", "Y", 3, "cites"),  # trùng cặp
        ref("X:D2", "X", 2, "cites"),  # tự trỏ
        ref("X:D2", "X", 99, "cites"),  # Điều không tồn tại
        ref("X:D2:K1", "Y", 3, "details"),
    ]
    pq.write_table(
        pa.table(
            {
                "index_version": [1] * len(refs),
                "src_id": [r[0] for r in refs],
                "dst_doc_code": [r[1] for r in refs],
                "dst_doc_number": ["n"] * len(refs),
                "dst_article": [r[2] for r in refs],
                "dst_clause": pa.array([None] * len(refs), pa.int64()),
                "dst_point": pa.array([None] * len(refs), pa.string()),
                "rel": [r[3] for r in refs],
            }
        ),
        tmp_path / "v1.legal_refs.parquet",
    )
    pq.write_table(pa.table({"code": ["X", "Y"]}), tmp_path / "v1.legal_docs.parquet")
    out = pair_candidates(tmp_path)
    assert [(p["src"], p["dst"], p["rel"]) for p in out] == [
        ("X:D2", "Y:D3", "details"),
        ("X:D1", "Y:D3", "cites"),
    ]
    assert out[0]["src_title"] == "Hai" and out[0]["dst_text"] == "nd3"
