import Link from "next/link";
import { Cu } from "@/components/mascot/cu";

export default function NotFound() {
  return (
    <div className="flex flex-col items-start gap-3 py-12">
      <Cu pose="sleep" size={140} enter />
      <h1 className="text-2xl font-semibold">Không tìm thấy trang</h1>
      <p className="text-muted-foreground">Trang bạn mở không tồn tại hoặc đã được chuyển đi.</p>
      <Link href="/" className="underline underline-offset-4">
        Về trang hỏi đáp
      </Link>
    </div>
  );
}
