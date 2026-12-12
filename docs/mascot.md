# Cú — mascot kit / Bộ nhận diện mascot Cú

Cú is a scholarly owl (cú) with round glasses, standing on two law books. *Cú là chú cú đeo kính tròn, đứng trên chồng hai cuốn sách luật.*

## 1. Why this design / Vì sao thiết kế thế này

| Choice / Lựa chọn | Reason / Lý do |
|---|---|
| Owl + round glasses | Wisdom and careful reading, fits a Q&A assistant / Thông thái, đọc kỹ — hợp trợ lý hỏi đáp |
| Stands on two books (red + pine) | The legal corpus the answers are grounded in / Kho văn bản luật làm căn cứ cho câu trả lời |
| Front view, symmetric | Reads as a calm, trustworthy "face" in a chat UI; Én (the other repo) is side-view and flying / Khác hẳn mascot én bên repo kia |
| Warm walnut palette | Different family from Én's blue; paper-and-wood feel / Khác tông xanh của én |
| Poses = RAG states | Each pose maps to something the app really does / Mỗi pose khớp một trạng thái thật của app |

## 2. Palette / Bảng màu

| Name | Hex | Use / Dùng cho |
|---|---|---|
| Nâu óc chó | `#7B4A2B` | body / thân |
| Nâu đậm | `#4F301C` | wings, glasses / cánh, gọng kính |
| Kem giấy | `#F8EBCD` | face disc, belly / mặt, bụng |
| Vàng mắt | `#F4B63B` | eyes / mắt |
| Cam mỏ | `#E5822B` | beak, feet / mỏ, chân |
| Đỏ son | `#B3262E` | book, shield, "Điều" chip / sách, khiên |
| Xanh thông | `#1F6F6B` | book, "Khoản" chip |
| Mực | `#2A1A12` | pupils, text on light / đồng tử, chữ nền sáng |
| Đêm | `#1D2440` | dark banner background / nền banner tối |

## 3. Poses → app states / Tư thế → trạng thái app

These match the features listed in the README. *Khớp các tính năng trong README.*

| File | Pose | Use it when / Dùng khi | Motion |
|---|---|---|---|
| `cu-hello.svg` | waves, "Xin chào!" | empty chat / chưa có hội thoại | wing wave 0.6 s, bubble pops every 4.8 s |
| `cu-idle.svg` | reading | ready, waiting for a question / sẵn sàng | pupils sweep like reading, slow tilt |
| `cu-search.svg` | magnifier | hybrid retrieval + rerank running / đang truy xuất | lens sweeps 1.6 s, pupils follow |
| `cu-cite.svg` | open book + chips | answer finished with Điều / Khoản sources / có trích dẫn | chips pop in turn, owl bobs |
| `cu-unsure.svg` | shrug + "?" | confidence too low → refusal / từ chối vì chưa đủ căn cứ | slow tilt, "?" floats |
| `cu-sleep.svg` | asleep, moon | offline mode: self-hosted LLM unavailable / chế độ offline | breathing 3 s, Z's rise |
| `cu-guard.svg` | red shield | prompt-injection, PII or rate-limit blocked / bị chặn | shield pulses, ring ripples |
| `cu-static.svg` | no motion | README logo, print, places that block animation | none |

All animated files are **single self-contained SVGs** (CSS inside). They work in the GitHub README through `<img>`, in browsers, and in Next.js through `<img>`; they stop when the viewer enables *Reduce motion*.

### Shared timing / Thông số chung
- Blink: every 4.8 s (scaleY 1 → .08 → 1). Ear tufts twitch once each per 4.8 s, at different moments so it never looks mechanical.
- Easing: `cubic-bezier(.45,0,.55,1)` for loops, overshoot (`pop`) for chips and bubbles.
- Everything loops in 4.8 s (3 s for sleep), so the GIFs loop seamlessly.

## 4. Add to the repo / Thêm vào repo

The README currently shows `frontend/src/app/icon.svg` as "Owl mascot logo" at 96×96.

1. **App icon / favicon**: replace `frontend/src/app/icon.svg` with `assets/mascot/favicon.svg`; add `favicon.ico` as `frontend/src/app/favicon.ico` and `favicon-180.png` as `frontend/src/app/apple-icon.png`.
2. **README header** (put the banner at the top; keep the small logo if you like, pointing to `assets/mascot/cu-static.svg`):

```html
<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)"  srcset="assets/mascot/banner-dark-en.svg">
    <img alt="Labor Law Assistant" src="assets/mascot/banner-light-en.svg" width="100%">
  </picture>
</p>
```

   Use `banner-*-vi.svg` for a Vietnamese README.
3. **Social preview**: Settings → General → Social preview → `social-preview.png` (1280×640).
4. **Avatar**: `avatar-512.png`.
5. **GIFs** (Slack, Notion, places that block SVG animation): `assets/mascot/gif/`.
6. Merge this page into `docs/design-system.md` (it already covers the UI and mascot).

## 5. Use in the Next.js UI / Dùng trong giao diện

1. Copy `assets/mascot/cu-*.svg` → `frontend/public/mascot/`
2. Copy `components/cu-mascot/` → `frontend/src/components/` and import the CSS once in the root layout.
3. Use it:

```tsx
import { CuMascot, poseFor } from "@/components/cu-mascot/CuMascot";

<CuMascot
  key={pose}
  pose={poseFor({ offline, blocked, retrieving, refused, cited, greeting: messages.length === 0 })}
  size={120}
  enter
/>
```

`poseFor()` is the one place that maps state → pose. Alt text is Vietnamese by default (`locale="vi"`). Pass `decorative` if the text beside it already says the same thing.

## 6. Rules / Quy tắc
- Min size 24 px for the whole owl; below that use `favicon.svg` (face crop).
- Keep clear space of at least one eye-width around it. Don't recolour; don't squash.
- One animated Cú per screen. Use `guard` and `unsure` only for the real states, never as decoration.
- The mascot never "gives legal advice": next to it keep the line *Chỉ để tham khảo, không phải tư vấn pháp lý.* (as the README already says).
- Original artwork; no third-party character or logo is used.

## 7. Regenerate / Tạo lại
`tools/mascot/` is the generator (Python 3 + `fonttools`, `rsvg-convert`, ImageMagick; Playwright + Chromium for GIFs). Colours are in `owl.py → PAL`, shapes and poses in `owl.py`, banners in `build.py`.

```bash
cd tools/mascot && EN_OUT=../.. python3 build.py     # SVG + PNG + icons
EN_OUT=../.. bash gifs.sh                            # optional GIFs
```
