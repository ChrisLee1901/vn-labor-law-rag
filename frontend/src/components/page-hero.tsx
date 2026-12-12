import type { ReactNode } from "react";
import { Cu, type CuPose } from "@/components/mascot/cu";

type Props = {
  pose: CuPose;
  eyebrow: string;
  title: string;
  children: ReactNode;
  /** h1 thật khi true; trang chat đã có h1 riêng thì để false. */
  size?: number;
};

/** Sân khấu của Cú: đèn bàn ấm sau lưng, bóng đổ dưới chân, tiêu đề chữ có chân. Dùng chung cho các trang chính. */
export function PageHero({ pose, eyebrow, title, children, size = 176 }: Props) {
  return (
    <section className="hero-stage reveal relative isolate overflow-hidden rounded-3xl border px-5 py-6 sm:px-9 sm:py-8">
      <div className="flex flex-col items-center gap-4 text-center sm:flex-row sm:items-center sm:gap-9 sm:text-left">
        <div className="hero-perch relative shrink-0" style={{ width: size, height: size }}>
          <Cu pose={pose} size={size} enter className="relative z-10 size-full" />
        </div>
        <div className="min-w-0 space-y-3">
          <p className="inline-flex items-center gap-2 rounded-full border border-cite-border bg-cite px-3 py-1 text-xs font-semibold tracking-wide text-cite-foreground uppercase">
            <span aria-hidden className="size-1.5 rounded-full bg-current" />
            {eyebrow}
          </p>
          <h1 className="text-3xl leading-tight sm:text-4xl">{title}</h1>
          <div className="max-w-(--measure) text-base text-muted-foreground">{children}</div>
        </div>
      </div>
    </section>
  );
}
