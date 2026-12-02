import { cn } from "@/lib/utils";

export type OwlState = "idle" | "thinking" | "happy" | "sleepy" | "refuse";

interface Props {
  state?: OwlState;
  /** Cạnh của khung vuông, px. */
  size?: number;
  className?: string;
}

/** Cú Luật, linh vật của trang. Trang trí thuần túy nên ẩn khỏi trình đọc màn hình; chuyển động nằm trong globals.css (.owl). */
export function Owl({ state = "idle", size = 64, className }: Props) {
  return (
    <svg
      viewBox="0 0 64 64"
      width={size}
      height={size}
      aria-hidden
      focusable="false"
      data-state={state}
      className={cn("owl shrink-0", className)}
    >
      <g className="owl-all">
        {/* chân */}
        <rect x="21" y="56" width="8" height="4" rx="2" fill="var(--owl-beak)" />
        <rect x="35" y="56" width="8" height="4" rx="2" fill="var(--owl-beak)" />
        {/* tai và thân */}
        <path d="M13 16 20 7l5 8zM51 16 44 7l-5 8z" fill="var(--owl-body)" />
        <ellipse cx="32" cy="37" rx="23" ry="21" fill="var(--owl-body)" />
        {/* cánh */}
        <path d="M11 30c-6 6-6 17 2 22 4-6 5-14-2-22zM53 30c6 6 6 17-2 22-4-6-5-14 2-22z" fill="var(--owl-wing)" />
        {/* bụng và dấu § */}
        <ellipse cx="32" cy="46" rx="13" ry="12" fill="var(--owl-belly)" />
        <text x="32" y="52" textAnchor="middle" fontSize="15" fontWeight="700" fill="var(--owl-beak)" stroke="var(--owl-ink)" strokeWidth="0.4" fontFamily="serif">
          §
        </text>
        {/* mắt */}
        <g className="owl-eyes">
          <circle cx="23" cy="30" r="9" fill="var(--owl-eye)" />
          <circle cx="41" cy="30" r="9" fill="var(--owl-eye)" />
          <g className="owl-pupils">
            <circle cx="24" cy="31" r="4.2" fill="var(--owl-ink)" />
            <circle cx="40" cy="31" r="4.2" fill="var(--owl-ink)" />
            <circle cx="25.4" cy="29.4" r="1.2" fill="var(--owl-eye)" />
            <circle cx="41.4" cy="29.4" r="1.2" fill="var(--owl-eye)" />
          </g>
          <ellipse className="owl-lid" cx="23" cy="30" rx="9.4" ry="9.4" fill="var(--owl-body)" />
          <ellipse className="owl-lid" cx="41" cy="30" rx="9.4" ry="9.4" fill="var(--owl-body)" />
        </g>
        {/* mắt cười khi vui */}
        <g className="owl-happy-eyes" fill="none" stroke="var(--owl-eye)" strokeWidth="3" strokeLinecap="round">
          <path d="M16.5 31q6.5-8 13 0M34.5 31q6.5-8 13 0" />
        </g>
        {/* mỏ */}
        <path d="M32 35.5 28.5 40.5q3.5 3 7 0z" fill="var(--owl-beak)" />
      </g>
      {/* ba chấm khi suy nghĩ */}
      <g className="owl-dots" fill="var(--owl-beak)">
        <circle cx="26" cy="3" r="1.8" />
        <circle cx="32" cy="3" r="1.8" />
        <circle cx="38" cy="3" r="1.8" />
      </g>
      {/* z z khi ngủ */}
      <g fill="var(--owl-beak)" fontFamily="serif" fontWeight="700">
        <text className="owl-z" x="48" y="14" fontSize="9">z</text>
        <text className="owl-z" x="54" y="8" fontSize="7">z</text>
      </g>
    </svg>
  );
}
