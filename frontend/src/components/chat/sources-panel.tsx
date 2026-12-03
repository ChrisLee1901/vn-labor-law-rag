"use client";

import Link from "next/link";
import { useEffect, useRef } from "react";
import { ChevronDown } from "lucide-react";
import { Collapsible, CollapsibleContent, CollapsibleTrigger } from "@/components/ui/collapsible";
import type { StepItem } from "@/lib/api-types";
import type { SourceItem } from "@/lib/chat-types";
import { isSafeSourceUrl } from "@/lib/docs-cache";
import { cn, focusRing } from "@/lib/utils";
import { SourceEffectiveness } from "./source-info";

/** Danh sách S1..Sn của câu trả lời đang chọn; mục đang xem có gạch chân màu cite. */
const STEP_LABELS: Record<string, string> = {
  plan: "Phân tích",
  search: "Tìm kiếm",
  check: "Kiểm tra",
  follow_refs: "Theo dẫn chiếu",
  retry: "Tìm lại",
};

export function SourcesPanel({ sources, activeId, steps }: { sources: SourceItem[]; activeId?: string; steps?: StepItem[] }) {
  const activeRef = useRef<HTMLLIElement>(null);
  useEffect(() => {
    activeRef.current?.scrollIntoView?.({ block: "nearest" });
  }, [activeId]);

  if (sources.length === 0)
    return <p className="text-sm text-muted-foreground">Nguồn trích dẫn của câu trả lời sẽ hiện ở đây.</p>;

  return (
    <div className="space-y-3">
    {steps && steps.length > 0 && (
      <Collapsible className="rounded-md border border-border bg-card text-sm">
        <CollapsibleTrigger className={cn("group flex w-full items-center justify-between rounded-md px-3 py-2 font-medium", focusRing)}>
          Cách tìm
          <ChevronDown aria-hidden className="size-4 text-muted-foreground transition-transform group-data-[state=open]:rotate-180" />
        </CollapsibleTrigger>
        <CollapsibleContent>
          <ol className="space-y-2 border-t border-border px-3 py-2">
            {steps.map((st, i) => (
              <li key={i} className="space-y-0.5">
                <span className="text-xs font-semibold text-muted-foreground">{STEP_LABELS[st.step] ?? st.step}</span>
                <p className="leading-snug">{st.detail}</p>
              </li>
            ))}
          </ol>
        </CollapsibleContent>
      </Collapsible>
    )}
    <ol className="space-y-3">
      {sources.map((s) => {
        const active = s.id === activeId;
        return (
          <li
            key={s.id}
            ref={active ? activeRef : undefined}
            aria-current={active ? "true" : undefined}
            className={cn("space-y-1.5 rounded-md border bg-card p-3 text-sm", active ? "border-cite-border" : "border-border")}
          >
            <p className="flex items-start gap-2">
              <span className="mt-0.5 shrink-0 rounded-sm border border-cite-border bg-cite px-1 text-xs font-semibold leading-5 text-cite-foreground">
                {s.id}
              </span>
              <span className={cn("font-medium leading-snug", active && "underline decoration-cite-foreground decoration-2 underline-offset-4")}>
                {s.title}
              </span>
            </p>
            <SourceEffectiveness url={s.url} />
            {isSafeSourceUrl(s.url) && (
              <div>
                <Link href={s.url} className={cn("font-medium text-primary underline underline-offset-4", focusRing)}>
                  Xem điều luật
                </Link>
              </div>
            )}
          </li>
        );
      })}
    </ol>
    </div>
  );
}
