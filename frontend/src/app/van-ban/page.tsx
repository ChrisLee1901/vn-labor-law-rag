import type { Metadata } from "next";
import Link from "next/link";
import { Cu } from "@/components/mascot/cu";
import { DocsError } from "@/components/docs/docs-error";
import { EffectivenessBadge } from "@/components/effectiveness-badge";
import type { DocSummary } from "@/lib/api-types";
import { fetchDocs } from "@/lib/api-server";
import { effectiveness, vnDate } from "@/lib/docs-cache";
import { DOC_TYPE_LABEL, sortDocs } from "@/lib/docs-view";
import { cn, focusRing } from "@/lib/utils";

export const metadata: Metadata = {
  title: "Văn bản pháp luật",
  description: "Các văn bản pháp luật lao động và bảo hiểm xã hội dùng làm căn cứ cho câu trả lời.",
};

// Render theo yêu cầu (không phải ISR): build không gọi API (build offline vẫn qua) và thẻ lỗi không bị đóng băng
// vào trang tĩnh. Mỗi lượt xem vẫn chạy function, nhưng fetch có `next.revalidate: 3600` nên trúng Data Cache
// (xem api-server.ts). Không thêm `cache: "no-store"`/`fetchCache`: sẽ tắt cache 1 giờ.
export const dynamic = "force-dynamic";

function DocCard({ doc, now, index }: { doc: DocSummary; now: Date; index: number }) {
  return (
    <li
      className="reveal space-y-3 rounded-md border bg-card p-4 transition duration-200 ease-out hover:-translate-y-0.5 hover:border-ring/40 hover:shadow-md"
      style={{ "--i": Math.min(index, 8) } as React.CSSProperties}
    >
      <div className="space-y-1">
        {doc.number && <p className="text-sm font-medium text-muted-foreground">{doc.number}</p>}
        <h2 className="text-lg leading-snug [overflow-wrap:anywhere]">
          <Link href={`/van-ban/${doc.code}`} className={cn("underline-offset-4 hover:underline", focusRing)}>
            {doc.title ?? doc.number ?? doc.code}
          </Link>
        </h2>
      </div>
      <div className="flex flex-wrap items-center gap-x-4 gap-y-2 text-sm text-muted-foreground">
        <EffectivenessBadge eff={effectiveness(doc, now)} />
        <span>{DOC_TYPE_LABEL[doc.doc_type]}</span>
        <span>Hiệu lực từ {vnDate(doc.effective_from)}</span>
        <span>{doc.articles} Điều</span>
      </div>
    </li>
  );
}

export default async function DocsPage() {
  let docs: DocSummary[] | null = null;
  try {
    docs = await fetchDocs();
  } catch {
    // hiện thẻ lỗi bên dưới
  }
  const now = new Date();

  return (
    <div className="space-y-6">
      <header className="flex items-center justify-between gap-4">
        <div className="space-y-2">
          <h1 className="text-2xl sm:text-3xl">Văn bản pháp luật</h1>
          <p className="max-w-[var(--measure)] text-muted-foreground">
            Các văn bản trợ lý dùng làm căn cứ. Đang hiệu lực xếp trước, trong mỗi nhóm văn bản mới nhất xếp trước.
          </p>
        </div>
        <Cu pose="idle" size={96} className="hidden sm:block" />
      </header>
      {docs?.length === 0 ? (
        <p className="text-muted-foreground">Chưa có văn bản nào.</p>
      ) : docs ? (
        <ul className="grid gap-4 sm:grid-cols-2">
          {sortDocs(docs, now).map((d, i) => (
            <DocCard key={d.code} doc={d} now={now} index={i} />
          ))}
        </ul>
      ) : (
        <DocsError message="Không tải được danh sách văn bản. Vui lòng thử lại sau." retryHref="/van-ban" />
      )}
    </div>
  );
}
