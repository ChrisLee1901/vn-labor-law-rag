/** Template (khác layout) dựng lại mỗi lần đổi trang nên hiệu ứng vào trang chạy lại. */
export default function Template({ children }: { children: React.ReactNode }) {
  return <div className="page-in">{children}</div>;
}
