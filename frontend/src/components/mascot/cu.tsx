"use client";

import { useEffect, useRef, useState, type CSSProperties } from "react";
import { cn } from "@/lib/utils";
import { ThinkingDots } from "@/components/mascot/thinking-dots";

/**
 * Cú, linh vật của trang. Mỗi tư thế là một SVG tự chuyển động (CSS nằm trong file), nên dùng <img> thường.
 * KHÔNG dùng next/image: nó nén lại SVG và làm mất chuyển động. Bộ ảnh nằm ở public/mascot, nguồn ở assets/mascot.
 */
export type CuPose = "hello" | "idle" | "search" | "cite" | "unsure" | "sleep" | "guard" | "static";

const ALT: Record<CuPose, string> = {
  hello: "Cú vẫy cánh chào",
  idle: "Cú đang đọc sách",
  search: "Cú đang tra cứu bằng kính lúp",
  cite: "Cú cầm sách mở, kèm trích dẫn Điều, Khoản",
  unsure: "Cú chưa chắc chắn nên từ chối trả lời",
  sleep: "Cú đang ngủ (chế độ offline)",
  guard: "Cú giơ khiên chặn yêu cầu không an toàn",
  static: "Cú, linh vật của trợ lý",
};

type Props = {
  pose?: CuPose;
  size?: number;
  /** Nhảy vào khi xuất hiện; thêm key={pose} để chạy lại mỗi lần đổi tư thế. */
  enter?: boolean;
  /** Ẩn khỏi trình đọc màn hình khi chữ bên cạnh đã nói đủ. */
  decorative?: boolean;
  className?: string;
  style?: CSSProperties;
};

export function Cu({ pose = "idle", size = 96, enter = false, decorative = false, className, style }: Props) {
  return (
    // eslint-disable-next-line @next/next/no-img-element
    <img
      src={`/mascot/cu-${pose}.svg`}
      width={size}
      height={size}
      alt={decorative ? "" : ALT[pose]}
      aria-hidden={decorative || undefined}
      draggable={false}
      className={cn("cu-mascot shrink-0", enter && "cu-enter", className)}
      style={style}
    />
  );
}

// Mẹo dùng app, không đưa nhận định pháp lý nào.
const TIPS = [
  "Nêu rõ tên văn bản hoặc số Điều để Cú tra nhanh và đúng hơn.",
  "Bấm vào mã Điều trong câu trả lời để xem nguyên văn ở bảng Nguồn.",
  "Cú chỉ trả lời theo các văn bản đã nạp. Chưa đủ căn cứ, Cú sẽ nói thẳng.",
  "Hỏi về hợp đồng, tiền lương, thời giờ làm việc, kỷ luật hay BHXH đều được.",
  "Đây là thông tin tham khảo, không thay thế tư vấn pháp lý chính thức.",
];

let nextTip = 0; // giữ mạch mẹo khi thẻ chờ được dựng lại giữa chừng

/**
 * Thẻ chờ: lúc mô hình tra cứu và suy luận, mắt người dùng có chỗ để nhìn.
 * Chạm vào Cú: Cú nhảy, vẫy chào và đổi sang mẹo kế tiếp. Chữ trạng thái là nhãn cho trình đọc màn hình.
 */
export function CuWaiting({ label }: { label: string }) {
  const [tip, setTip] = useState(nextTip % TIPS.length);
  const [hops, setHops] = useState(0);
  const [waving, setWaving] = useState(false);
  const timer = useRef<ReturnType<typeof setTimeout>>(undefined);

  const advance = () => {
    nextTip += 1;
    setTip(nextTip % TIPS.length);
  };

  useEffect(() => {
    const t = setInterval(advance, 6000);
    return () => clearInterval(t);
  }, []);
  useEffect(() => () => clearTimeout(timer.current), []);

  function poke() {
    advance();
    setHops((h) => h + 1);
    setWaving(true);
    clearTimeout(timer.current);
    timer.current = setTimeout(() => setWaving(false), 1800);
  }

  return (
    <div className="reveal flex items-center gap-3 sm:gap-4">
      <button
        type="button"
        onClick={poke}
        aria-label="Chạm vào Cú để xem mẹo"
        className="cu-poke -m-1 rounded-2xl p-1 outline-none focus-visible:ring-3 focus-visible:ring-ring/60"
      >
        <span key={hops} className={cn("block", hops > 0 && "cu-hop")}>
          <Cu pose={waving ? "hello" : "search"} size={112} decorative className="size-24 sm:size-28" />
        </span>
      </button>
      <div className="min-w-0 space-y-2">
        <p className="flex items-center gap-2 text-sm font-medium text-foreground">
          {label} <ThinkingDots />
        </p>
        <p key={tip} aria-hidden className="cu-tip max-w-(--measure) rounded-xl rounded-bl-sm border border-cite-border bg-cite px-3 py-2 text-sm text-cite-foreground">
          {TIPS[tip]}
          <span className="mt-1 block text-xs opacity-70">Chạm vào Cú để xem mẹo khác</span>
        </p>
      </div>
    </div>
  );
}
