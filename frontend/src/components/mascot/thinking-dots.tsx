/** Ba chấm nhảy thay vòng quay; phần chữ bên cạnh vẫn là nhãn cho trình đọc màn hình. */
export function ThinkingDots() {
  return (
    <span aria-hidden className="thinking-dots inline-flex items-center">
      <span />
      <span />
      <span />
    </span>
  );
}
