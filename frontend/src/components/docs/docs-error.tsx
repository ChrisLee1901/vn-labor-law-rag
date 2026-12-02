import { Owl } from "@/components/mascot/owl";
import { cn, focusRing } from "@/lib/utils";

/** Thẻ lỗi thân thiện; "Thử lại" là liên kết thường để tải lại trang (server fetch chạy lại). */
export function DocsError({ message, retryHref }: { message: string; retryHref: string }) {
  return (
    <div role="alert" className="reveal flex max-w-[var(--measure)] items-center gap-4 rounded-md border bg-card p-4">
      <Owl state="sleepy" size={72} />
      <div className="space-y-3">
        <p>{message}</p>
        <a href={retryHref} className={cn("inline-block font-medium text-primary underline underline-offset-4", focusRing)}>
          Thử lại
        </a>
      </div>
    </div>
  );
}
