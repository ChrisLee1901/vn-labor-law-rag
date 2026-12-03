import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it } from "vitest";
import { SourcesPanel } from "./sources-panel";

describe("SourcesPanel", () => {
  it("links only well-formed source urls", () => {
    render(
      <SourcesPanel
        sources={[
          { id: "S1", url: "/van-ban/ND293-2025#D3", title: "Hợp lệ" },
          { id: "S2", url: "javascript:alert(1)", title: "Tiêm mã" },
          { id: "S3", url: "//evil.com#D1", title: "Ngoài" },
          { id: "S4", url: "/van-ban/../admin#D1", title: "Đi lên" },
        ]}
      />,
    );
    expect(screen.getAllByRole("link")).toHaveLength(1);
    expect(screen.getByRole("link")).toHaveAttribute("href", "/van-ban/ND293-2025#D3");
    expect(screen.getByText("Tiêm mã")).toBeInTheDocument();
  });

  const src = [{ id: "S1", url: "/van-ban/BLLD#D25", title: "Thử việc" }];

  it("shows retrieval steps in a closed-by-default collapsible", async () => {
    render(
      <SourcesPanel
        sources={src}
        steps={[
          { step: "plan", detail: "Tách thành 2 ý" },
          { step: "follow_refs", detail: "Theo dẫn chiếu Điều 25" },
        ]}
      />,
    );
    const btn = screen.getByRole("button", { name: /Cách tìm/ });
    expect(btn).toHaveAttribute("aria-expanded", "false");
    await userEvent.click(btn);
    expect(btn).toHaveAttribute("aria-expanded", "true");
    expect(screen.getByText("Tách thành 2 ý")).toBeInTheDocument();
    expect(screen.getByText("Theo dẫn chiếu")).toBeInTheDocument();
  });

  it("renders no steps block without steps", () => {
    render(<SourcesPanel sources={src} />);
    expect(screen.queryByRole("button", { name: /Cách tìm/ })).toBeNull();
  });
});
