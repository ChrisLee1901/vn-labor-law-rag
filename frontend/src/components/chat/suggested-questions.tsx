/** Lấy từ eval/golden/v1.jsonl (q039/q067 diễn đạt lại theo năm, q087, q032, q001, q008, q054). */
export const SUGGESTED_QUESTIONS = [
  "Năm 2026, lương tối thiểu tháng vùng I là bao nhiêu?",
  "Từ 1/1/2027, lương tối thiểu tháng vùng I là bao nhiêu?",
  "Công ty sắp họp xử lý kỷ luật tôi. Họ phải báo trước ít nhất mấy ngày, và trong buổi họp tôi có quyền gì?",
  "Vị trí cần bằng cao đẳng trở lên thì thử việc tối đa bao nhiêu ngày?",
  "Vợ sinh thường một bé thì chồng đang đóng BHXH được nghỉ hưởng thai sản mấy ngày?",
  "Hợp đồng 6 tháng và hợp đồng 2 năm thì thời gian báo trước khi nghỉ việc khác nhau thế nào?",
] as const;

const TOPICS = [
  ["Lương", "bg-[oklch(0.93_0.06_80)] text-[oklch(0.4_0.09_65)] dark:bg-[oklch(0.34_0.06_75)] dark:text-[oklch(0.88_0.09_85)]"],
  ["Lương", "bg-[oklch(0.93_0.06_80)] text-[oklch(0.4_0.09_65)] dark:bg-[oklch(0.34_0.06_75)] dark:text-[oklch(0.88_0.09_85)]"],
  ["Kỷ luật", "bg-[oklch(0.94_0.04_25)] text-[oklch(0.44_0.15_27)] dark:bg-[oklch(0.32_0.08_25)] dark:text-[oklch(0.88_0.08_25)]"],
  ["Thử việc", "bg-[oklch(0.93_0.04_190)] text-[oklch(0.38_0.07_190)] dark:bg-[oklch(0.32_0.05_190)] dark:text-[oklch(0.86_0.07_190)]"],
  ["BHXH", "bg-[oklch(0.93_0.05_150)] text-[oklch(0.36_0.09_150)] dark:bg-[oklch(0.3_0.06_150)] dark:text-[oklch(0.88_0.1_150)]"],
  ["Hợp đồng", "bg-[oklch(0.93_0.04_190)] text-[oklch(0.38_0.07_190)] dark:bg-[oklch(0.32_0.05_190)] dark:text-[oklch(0.86_0.07_190)]"],
] as const;

export function SuggestedQuestions({ onPick }: { onPick: (q: string) => void }) {
  return (
    <ul aria-label="Câu hỏi gợi ý" className="grid gap-3 sm:grid-cols-2">
      {SUGGESTED_QUESTIONS.map((q, i) => (
        <li key={q} className="reveal flex" style={{ "--i": i + 2 } as React.CSSProperties}>
          <button
            type="button"
            onClick={() => onPick(q)}
            className="group/q flex min-h-24 w-full flex-col items-start gap-2 rounded-2xl border bg-card p-4 text-left shadow-xs transition duration-200 ease-out hover:-translate-y-1 hover:border-cite-border hover:shadow-lg active:translate-y-0 focus-visible:outline-none focus-visible:ring-3 focus-visible:ring-ring/60"
          >
            <span className={`rounded-full px-2.5 py-0.5 text-xs font-semibold ${TOPICS[i][1]}`}>{TOPICS[i][0]}</span>
            <span className="text-sm leading-snug text-card-foreground">{q}</span>
          </button>
        </li>
      ))}
    </ul>
  );
}
