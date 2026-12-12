// Sinh 5 sơ đồ kiểu Excalidraw vào docs/diagrams/. Chạy: npm i && node diagrams.mjs
import { Diagram, C } from "./lib.mjs";
const OUT = new URL("../../docs/diagrams/", import.meta.url).pathname.replace(/^\/([A-Za-z]:)/, "$1");
const title = (d, a, b) => { d.text(d.w / 2, 18, a, { size: 34, color: "#495057", align: "center" }); d.text(d.w / 2, 62, b, { size: 24, color: "#495057", align: "center" }); };
const T = "#343a40";

// ---------- 1. Kiến trúc tổng thể ----------
{
  const d = new Diagram(1900, 1200);
  title(d, "Vietnamese Labor Law RAG: System Architecture", "Next.js + FastAPI on Vercel, Supabase pgvector, LLM / embedder / reranker self-hosted on Kaggle via ngrok");
  d.zone(20, 150, 300, 840, C.purple, "External", "tl");
  d.box(60, 230, 220, 90, "User\n(Browser)", C.blue);
  d.box(60, 400, 220, 90, "Engineer", C.blue);
  d.box(60, 570, 220, 90, "GitHub Repo", C.ink);
  d.zone(400, 150, 830, 350, C.green, "Vercel Namespace (Services, syd1)", "tl");
  d.box(430, 230, 220, 100, "Next.js 16\nApp Router\nstreaming chat UI", C.blue, { size: 19 });
  d.box(780, 230, 260, 100, "FastAPI (api/)\nPOST /api/chat\nGET /api/docs", C.blue, { size: 19 });
  d.box(780, 380, 220, 80, "Security middleware\nrate limit, PII redact", C.purple, { size: 16 });
  d.box(1080, 380, 120, 80, "Langfuse\ntracing", C.teal, { size: 17 });
  d.zone(1300, 150, 580, 490, C.blue, "Supabase Namespace (1 project)", "tl");
  d.box(1340, 230, 500, 100, "Postgres + pgvector\nhalfvec(1024) + tsvector, pooler :6543", C.blue, { size: 19 });
  d.box(1340, 370, 240, 90, "legal_docs\narticles (633)\nlegal_refs", C.green, { size: 18 });
  d.box(1600, 370, 240, 90, "chunks (<= 450 tok)\nembedding + fts", C.green, { size: 18 });
  d.box(1340, 490, 240, 90, "hybrid_search()\nRRF dense + FTS", C.yellow, { size: 18 });
  d.box(1600, 490, 240, 90, "canned_answers\napp_config (index vN)\nfeedback", C.yellow, { size: 17 });
  d.zone(400, 570, 900, 380, C.orange, "LLM Namespace (Kaggle T4 x2, on only during demos)", "bl");
  d.box(440, 660, 170, 100, "ngrok\nstatic domain\nallowlist regex", C.gray, { size: 16 });
  d.box(660, 660, 210, 100, "Gateway FastAPI\nbearer token", C.orange, { size: 19 });
  d.box(960, 610, 320, 80, "Qwen3-8B Q5_K_M\nllama.cpp (GPU0)", C.red, { size: 18 });
  d.box(960, 710, 320, 80, "Embedder (GPU1)\nVietnamese_Embedding", C.red, { size: 18 });
  d.box(960, 810, 320, 80, "Reranker (GPU1)\nVietnamese_Reranker", C.red, { size: 18 });
  d.zone(1360, 700, 520, 290, C.purple, "Offline pipelines (pipelines/)", "bl");
  d.box(1390, 750, 210, 80, "download\nextract / structure", C.teal, { size: 17 });
  d.box(1660, 750, 190, 80, "chunk\nlegal_refs (regex)", C.teal, { size: 17 });
  d.box(1390, 860, 210, 70, "ingest\nembed via gateway", C.teal, { size: 17 });
  d.box(1660, 860, 190, 70, "export_index\nparquet for CI", C.teal, { size: 17 });
  d.zone(20, 1020, 1860, 160, C.pink, "CI/CD + Ops (GitHub Actions)", "tr");
  [["ci.yml", "lint, test, ci-ok", 60, 230], ["eval-retrieval / eval-full", "gate on frozen index", 330, 330], ["deploy.yml (main)", "supabase push, vercel --prebuilt", 700, 380], ["keepalive.yml", "cron ping /api/cron/keepalive", 1110, 330], ["Secrets", "Kaggle / Vercel / GitHub", 1470, 260], ["Upstash", "rate limit", 1770, 100]]
    .forEach(([a, b, x, w]) => d.box(x, 1085, w, 70, `${a}\n${b}`, C.pink, { size: 16 }));
  d.arrow([[280, 275], [430, 275]]); d.text(335, 240, "HTTPS", { size: 16, color: T });
  d.arrow([[650, 280], [780, 280]]); d.text(690, 246, "/api/*", { size: 16, color: T });
  d.arrow([[1040, 265], [1340, 265]]); d.text(1170, 232, "SQL", { size: 16, color: T });
  d.arrow([[1040, 300], [1140, 300], [1140, 380]], { dash: true });
  d.arrow([[170, 490], [170, 570]]); d.text(185, 520, "git push", { size: 16, color: T });
  d.arrow([[170, 660], [170, 1085]], { dash: true }); d.text(185, 800, "push / PR", { size: 16, color: T });
  d.arrow([[1020, 330], [1020, 535], [525, 535], [525, 660]]); d.text(600, 500, "embed / rerank / chat SSE", { size: 17, color: T });
  d.arrow([[610, 710], [660, 710]]);
  d.arrow([[870, 710], [920, 710]], { head: false });
  d.arrow([[920, 650], [920, 850]], { head: false });
  d.arrow([[920, 650], [960, 650]]); d.arrow([[920, 750], [960, 750]]); d.arrow([[920, 850], [960, 850]]);
  d.arrow([[1700, 750], [1700, 600]], { dash: true }); d.text(1710, 650, "write index vN", { size: 16, color: T });
  d.arrow([[1390, 895], [1340, 895], [1340, 750], [1280, 750]], { dash: true });
  await d.save("system-architecture", OUT);
}

// ---------- 2. Luồng một câu hỏi ----------
{
  const d = new Diagram(1800, 960);
  title(d, "Life of One Question (online path)", "POST /api/chat: normalize, plan (optional), hybrid retrieve, rerank + expand, generate, validate citations, stream SSE");
  d.zone(40, 150, 1720, 290, C.blue, "FastAPI Namespace (backend/app)", "tl");
  const steps = [["1. Normalize\nNFC, as-of date,\nArticle refs", C.blue], ["2. Planner (opt.)\n1-3 sub-questions\nOFF in production", C.gray], ["3. Retrieve\nFTS + dense, RRF k=50\n40 candidates\nvalidity filter", C.green], ["4. Rerank + expand\ntop 6 parent Articles\n1-hop refs <= 4", C.green], ["5. Generate\nprompt answer_v3\nQwen3-8B stream", C.orange], ["6. Validate + stream\ncitations [S1..Sn]\ninjection guard", C.purple]];
  const xs = [85, 365, 645, 925, 1205, 1485], P = [];
  steps.forEach(([t, c], i) => P.push(d.box(xs[i], 240, 230, 160, t, c, { size: 18, dash: i === 1 })));
  for (let i = 0; i < 5; i++) d.arrow([[xs[i] + 230, 320], [xs[i + 1], 320]]);
  d.box(85, 560, 520, 110, "Offline mode (LLM down)\nFTS + regex ID lookup, canned answers, status badge", C.red, { size: 18 });
  d.box(645, 560, 230, 110, "Supabase\nhybrid_search()\nlegal_refs", C.yellow, { size: 18 });
  d.box(925, 560, 540, 110, "Kaggle gateway (ngrok)\n/v1/embeddings  /v1/rerank  /v1/chat/completions", C.orange, { size: 17 });
  d.box(1485, 560, 230, 110, "Browser\nstreaming answer\n+ sources panel", C.blue, { size: 18 });
  d.arrow([[200, 400], [200, 560]], { dash: true }); d.text(215, 470, "gateway off / timeout 3 s", { size: 16, color: T });
  d.arrow([[700, 400], [700, 560]]); d.text(712, 470, "SQL", { size: 16, color: T });
  d.arrow([[1040, 400], [1040, 560]], { dash: true }); d.text(1055, 470, "rerank", { size: 16, color: T });
  d.arrow([[1320, 400], [1320, 560]], { dash: true }); d.text(1335, 470, "chat", { size: 16, color: T });
  d.arrow([[790, 400], [790, 500], [980, 500], [980, 560]], { dash: true }); d.text(800, 505, "embed question", { size: 16, color: T });
  d.arrow([[1600, 400], [1600, 560]]); d.text(1615, 470, "SSE", { size: 16, color: T });
  d.zone(40, 740, 1720, 190, C.yellow, "Key settings (each change needs eval results)", "tl");
  d.box(70, 800, 510, 100, "rrf_k=50, 40 candidates, top 6 Articles\n1-hop <= 4 passages, child <= 450 tokens", C.yellow, { size: 18 });
  d.box(640, 800, 510, 100, "Time-aware: effective_from <= as_of < effective_to\nstatus derived from dates, not hand-edited", C.yellow, { size: 18 });
  d.box(1210, 800, 510, 100, "Refusal: rerank score < tau -> 'no basis found'\nprompt-injection guard, PII redacted in logs", C.yellow, { size: 18 });
  await d.save("online-query-flow", OUT);
}

// ---------- 3. Pipeline ngoại tuyến + eval ----------
{
  const d = new Diagram(1800, 960);
  title(d, "Offline Ingest + Evaluation Pipeline", "Parse, chunk, embed, index as a new version, then gate it with eval before switching the active index");
  d.zone(40, 150, 1720, 290, C.purple, "Offline Pipelines (pipelines/, never deployed to Vercel)", "tl");
  const s = [["Download\ncongbao.chinhphu.vn\n8 legal documents", C.teal], ["Extract\nPDF / DOC / DOCX\nNFC normalize", C.teal], ["Structure\nChapter, Article,\nClause, Point", C.teal], ["Chunk\nchild <= 450 tokens\nlegal_refs (regex)", C.teal], ["Ingest\nembed via gateway\n--index-version N", C.orange], ["Export index\nparquet, frozen\nfor CI", C.teal]];
  const xs = [60, 330, 600, 870, 1140, 1410];
  s.forEach(([t, c], i) => d.box(xs[i], 240, i === 5 ? 250 : 220, 150, t, c, { size: 18 }));
  for (let i = 0; i < 5; i++) d.arrow([[xs[i] + 220, 315], [xs[i + 1], 315]]);
  d.box(700, 560, 280, 110, "Kaggle gateway\n/v1/embeddings\n(Vietnamese_Embedding)", C.orange, { size: 18 });
  d.box(1060, 560, 290, 110, "Supabase\nindex version N (new)\nactive stays at N-1", C.yellow, { size: 18 });
  d.box(1410, 560, 350, 110, "eval/index/*.parquet\n+ eval/golden/v1.jsonl\n(120 questions: dev 40, test 80)", C.green, { size: 17 });
  d.arrow([[1160, 390], [1160, 470], [840, 470], [840, 560]], { dash: true }); d.text(870, 478, "embed chunks", { size: 16, color: T });
  d.arrow([[1250, 390], [1250, 560]]); d.text(1262, 470, "write", { size: 16, color: T });
  d.arrow([[1535, 390], [1535, 560]]);
  d.zone(40, 710, 1720, 220, C.green, "Eval + release gate", "tl");
  d.box(1410, 780, 350, 110, "retrieval_eval\nfts / dense / hybrid\nreport test split only", C.green, { size: 18 });
  d.box(1030, 780, 320, 110, "answers eval\nfaithfulness, citations,\nrefusal, injection", C.green, { size: 18 });
  d.box(680, 780, 290, 110, "Gate (CI)\nfail on drop > 3 pts", C.red, { size: 18 });
  d.box(260, 780, 360, 110, "Switch active_index_version\nblue-green, rollback = set back", C.yellow, { size: 18 });
  d.arrow([[1585, 670], [1585, 780]]);
  d.arrow([[1410, 835], [1350, 835]]); d.arrow([[1030, 835], [970, 835]]); d.arrow([[680, 835], [620, 835]]);
  await d.save("offline-pipeline", OUT);
}

// ---------- 4. Tech stack ----------
{
  const d = new Diagram(1740, 1000);
  title(d, "Tech Stack", "Plain Python + SQL for retrieval (no LangChain / LlamaIndex), self-hosted models, free-tier hosting");
  const zones = [
    [40, 150, C.blue, "Frontend", ["Next.js 16\nApp Router", "TypeScript strict\nTailwind 4", "shadcn/ui\nAI Elements", "AI SDK (react)\nSSE streaming", "Vitest\nPlaywright", "pnpm\nESLint"]],
    [620, 150, C.green, "API (Vercel)", ["FastAPI\nPython 3.12", "psycopg 3\nSSE", "uv, ruff\npyright", "pytest + respx\n(no real network)", "Security middleware\nrate limit", "Plain Python\nADR 0003"]],
    [1200, 150, C.yellow, "Data (Supabase)", ["Postgres\npgvector", "halfvec(1024)\nHNSW", "tsvector\nfull-text", "hybrid_search()\nRRF dense + FTS", "legal_refs\n1-hop expansion", "Blue-green\nindex versions"]],
    [620, 590, C.orange, "Models (Kaggle)", ["Qwen3-8B Q5_K_M\nllama.cpp", "Vietnamese_Embedding\n(AITeamVN)", "Vietnamese_Reranker\n(AITeamVN)", "Gateway FastAPI\nbearer token", "T4 x2 GPUs\ndemo only", "ngrok static\ndomain"]],
    [40, 590, C.pink, "Ops + CI/CD", ["GitHub Actions\nci / eval / deploy", "Vercel\nServices", "Langfuse\ntracing", "Upstash Redis\nrate limit", "Docker pgvector\ntest DB", "Secrets in\nVercel / GitHub"]],
    [1200, 590, C.purple, "Evaluation", ["Golden set\n120 questions", "retrieval_eval\nfts / dense / hybrid", "answers eval\nfaithfulness", "Gate in CI\n> 3 pts drop", "Frozen index\n+ embedding cache", "Report test split\ntune on dev"]],
  ];
  for (const [x, y, c, label, chips] of zones) {
    d.zone(x, y, 500, 390, c, label, "tl");
    chips.forEach((t, i) => d.box(x + 25 + (i % 2) * 245, y + 70 + Math.floor(i / 2) * 100, 225, 80, t, c, { size: 18 }));
  }
  d.arrow([[540, 345], [620, 345]]); d.arrow([[1120, 345], [1200, 345]]);
  d.arrow([[870, 540], [870, 590]], { dash: true }); d.text(885, 550, "embed / rerank / chat", { size: 16, color: T });
  d.arrow([[1450, 540], [1450, 590]], { dash: true }); d.text(1465, 550, "frozen index", { size: 16, color: T });
  d.arrow([[290, 540], [290, 590]], { dash: true }); d.text(305, 550, "deploys", { size: 16, color: T });
  await d.save("tech-stack", OUT);
}

// ---------- 5. CI/CD ----------
{
  const d = new Diagram(1800, 640);
  title(d, "CI/CD and Operations", "Every change merges through a PR: tests, eval gate and ci-ok first; deploy to Vercel + Supabase from main");
  d.zone(20, 150, 240, 450, C.purple, "External", "tl");
  d.box(45, 230, 190, 80, "Engineer", C.blue);
  d.box(45, 400, 190, 80, "GitHub Repo", C.ink);
  d.zone(300, 150, 1000, 450, C.green, "GitHub Actions Namespace", "tl");
  d.box(330, 220, 220, 110, "ci.yml\nlint, tests, pyright\nmigration guard", C.green, { size: 17 });
  d.box(600, 220, 220, 110, "eval-retrieval\n/ eval-full\nfrozen index gate", C.green, { size: 17 });
  d.box(870, 220, 180, 110, "ci-ok\nrequired to merge", C.yellow, { size: 17 });
  d.box(1090, 220, 180, 110, "deploy.yml\non push to main", C.blue, { size: 17 });
  d.box(330, 400, 220, 100, "pgvector/pgvector:pg17\nservice container", C.gray, { size: 16 });
  d.box(600, 400, 220, 100, "GitHub Secrets\nVERCEL_*, SUPABASE_*", C.red, { size: 16 });
  d.box(870, 400, 400, 100, "keepalive.yml (cron)\ncalls /api/cron/keepalive with CRON_SECRET", C.teal, { size: 16 });
  d.zone(1360, 150, 420, 450, C.blue, "Production", "tl");
  d.box(1390, 220, 360, 100, "Vercel\nNext.js + FastAPI (--prebuilt)", C.blue, { size: 18 });
  d.box(1390, 400, 360, 100, "Supabase\nmigrations: supabase db push", C.yellow, { size: 18 });
  d.arrow([[140, 310], [140, 400]]); d.text(155, 340, "git push", { size: 16, color: T });
  d.arrow([[235, 440], [280, 440], [280, 275], [330, 275]]); d.text(292, 360, "PR", { size: 16, color: T });
  d.arrow([[550, 275], [600, 275]]); d.arrow([[820, 275], [870, 275]]); d.arrow([[1050, 275], [1090, 275]]);
  d.arrow([[440, 330], [440, 400]], { dash: true }); d.text(455, 350, "test DB", { size: 16, color: T });
  d.arrow([[1270, 260], [1390, 260]]); d.text(1300, 225, "deploy", { size: 16, color: T });
  d.arrow([[1270, 305], [1330, 305], [1330, 425], [1390, 425]], { dash: true }); d.text(1235, 342, "db push", { size: 16, color: T });
  d.arrow([[1270, 475], [1390, 475]], { dash: true }); d.text(1295, 445, "ping", { size: 16, color: T });
  await d.save("cicd", OUT);
}
console.log("done");
