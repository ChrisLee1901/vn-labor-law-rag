from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Env-driven settings. Everything is optional at import time; callers check what they need (e.g. DATABASE_URL)."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    DATABASE_URL: str | None = None
    LLM_BASE_URL: str | None = None
    LLM_API_KEY: str = ""
    CRON_SECRET: str | None = None
    EXPAND_MAX_EXTRA: int = 4  # số đoạn tối đa mở rộng theo tham chiếu 1 bước; 0 = tắt (dùng khi đo ablation)
    PLANNER_ENABLED: bool = True  # False = bỏ planner/grader, giữ luồng condense + một truy vấn (dùng khi đo ablation)
    PLANNER_GATE: bool = False  # True = chỉ gọi planner khi needs_planner (câu đơn bỏ qua, đi thẳng một truy vấn)
    PLANNER_N1_FALLBACK: bool = False  # True = planner trả < 2 ý thì đi đường baseline (không khối Các ý, không bước plan)
    PLANNER_KEEP_ORIGINAL: bool = False  # True = đường n >= 2 giữ thêm câu gốc (standalone) làm một truy vấn, như baseline
    CITE_INFER: bool = False  # True = câu trả lời không có thẻ [S#] mà nêu Điều chỉ khớp một nguồn thì nối "Căn cứ: [S#]" (tự gắn, không phải do LLM)
    SUFFICIENCY_MARGIN: float = 0.0  # > 0 = điểm rerank trong [tau, tau + margin) thì hỏi grader; thiếu căn cứ thì từ chối. 0 = tắt
    CORRECT_MAX_ROUNDS: int = 0  # số vòng grader + sửa lỗi tối đa; 0 = tắt grader
    ANSWER_PROMPT: str = "answer_v3"  # tên file trong llm/prompts/; đổi khi so sánh prompt (chỉ đo, không đổi mặc định)
    PLANNER_PROMPT: str = "planner_v1"  # tên file trong llm/prompts/; planner_v2 chỉ tách khi có >= 2 vấn đề pháp lý (chưa đo)
    LANGFUSE_PUBLIC_KEY: str | None = None
    LANGFUSE_SECRET_KEY: str | None = None
    LANGFUSE_HOST: str | None = None
    UPSTASH_REDIS_REST_URL: str | None = None
    UPSTASH_REDIS_REST_TOKEN: str | None = None


@lru_cache
def get_settings() -> Settings:
    return Settings()


# Giới hạn thời gian / kích thước của /api/chat (Vercel dừng function ở 120 s nên ngân sách tổng là 100 s).
CHAT_MAX_TOKENS = 1024  # max_tokens gửi cho LLM, chặn đầu ra lặp vô hạn
CHAT_BUDGET_S = 100.0  # tổng thời gian một request chat
CONDENSE_TIMEOUT_S = 8.0
PLAN_TIMEOUT_S = 10.0
GRADE_TIMEOUT_S = 10.0
PREFLIGHT_BUDGET_S = (
    45.0  # tính từ đầu build_plan; quá thì bỏ grader/correct để còn thời gian stream
)
EMBED_TIMEOUT_S = 8.0
RERANK_TIMEOUT_S = 8.0
LANGFUSE_FLUSH_TIMEOUT_S = (
    5.0  # tối đa chờ Langfuse flush (span, score) sau khi response đã đóng
)
