// Bộ vẽ kiểu Excalidraw: một mô hình phần tử -> file .excalidraw (sửa được) + SVG nét vẽ tay (roughjs) -> PNG.
import rough from "roughjs/bundled/rough.esm.js";
import fs from "node:fs";
import { createRequire } from "node:module";

const gen = rough.generator();
export const C = {
  blue: ["#1971c2", "#e7f5ff", "#a5d8ff"], green: ["#2f9e44", "#ebfbee", "#b2f2bb"], orange: ["#e8590c", "#fff4e6", "#ffd8a8"],
  purple: ["#9c36b5", "#f8f0fc", "#eebefa"], red: ["#e03131", "#ffe3e3", "#ffc9c9"], yellow: ["#e67700", "#fff9db", "#ffec99"],
  pink: ["#c2255c", "#fff0f6", "#fcc2d7"], teal: ["#0c8599", "#e3fafc", "#99e9f2"], gray: ["#495057", "#f1f3f5", "#ced4da"], ink: ["#1e1e1e", "#ffffff", "#ced4da"],
};
const FS = 20, LH = 1.25;
let seed = 1;
const nid = () => "e" + seed++;

export class Diagram {
  constructor(w, h) { this.w = w; this.h = h; this.els = []; }
  /** Vùng nền (namespace): tô nhạt, viền nhạt, nhãn màu đậm. pos: "tl" | "bl" | "br" | "tr" */
  zone(x, y, w, h, col, label, pos = "bl", { dash = false } = {}) {
    this.els.push({ k: "rect", x, y, w, h, stroke: col[2], fill: col[1], r: 24, sw: 3, dash, zone: true });
    const tx = pos.endsWith("l") ? x + 28 : x + w - 28, ty = pos.startsWith("t") ? y + 22 : y + h - 22 - 24;
    this.text(tx, ty, label, { color: col[0], size: 22, align: pos.endsWith("l") ? "left" : "right" });
  }
  box(x, y, w, h, text, col, { size = FS, fill, dash = false, tc, sw = 2.5, r = 14 } = {}) {
    this.els.push({ k: "rect", x, y, w, h, stroke: col[0], fill: fill ?? col[1], r, sw, dash, text, size, tc: tc ?? col[0] });
    return { x, y, w, h, cx: x + w / 2, cy: y + h / 2, r: x + w, b: y + h };
  }
  text(x, y, text, { color = "#1e1e1e", size = FS, align = "left" } = {}) {
    this.els.push({ k: "text", x, y, text, color, size, align });
  }
  arrow(pts, { dash = false, color = "#343a40", sw = 2.5, head = true } = {}) {
    this.els.push({ k: "arrow", pts, dash, color, sw, head });
  }
  // ---------- .excalidraw ----------
  toExcalidraw() {
    const out = [];
    const base = (o) => ({ angle: 0, backgroundColor: "transparent", fillStyle: "solid", strokeWidth: 2, strokeStyle: "solid", roughness: 1, opacity: 100, groupIds: [], frameId: null, roundness: null, seed: Math.floor(Math.random() * 2e9), version: 1, versionNonce: 1, isDeleted: false, boundElements: null, updated: 1, link: null, locked: false, ...o });
    const tx = (id, x, y, text, color, size, align, container) => {
      const lines = text.split("\n"); const w = Math.max(...lines.map((l) => l.length)) * size * 0.58, h = lines.length * size * LH;
      return base({ id, type: "text", x, y, width: w, height: h, strokeColor: color, text, fontSize: size, fontFamily: 8, textAlign: align, verticalAlign: container ? "middle" : "top", containerId: container ?? null, originalText: text, autoResize: true, lineHeight: LH });
    };
    for (const e of this.els) {
      if (e.k === "rect") {
        const id = nid(), el = base({ id, type: "rectangle", x: e.x, y: e.y, width: e.w, height: e.h, strokeColor: e.stroke, backgroundColor: e.fill, strokeWidth: e.sw, strokeStyle: e.dash ? "dashed" : "solid", roundness: { type: 3 }, boundElements: [] });
        out.push(el);
        if (e.text) {
          const tid = nid(), lines = e.text.split("\n"), w = Math.max(...lines.map((l) => l.length)) * e.size * 0.58, h = lines.length * e.size * LH;
          el.boundElements.push({ type: "text", id: tid });
          out.push(tx(tid, e.x + (e.w - w) / 2, e.y + (e.h - h) / 2, e.text, e.tc, e.size, "center", id));
        }
      } else if (e.k === "text") {
        const lines = e.text.split("\n"), w = Math.max(...lines.map((l) => l.length)) * e.size * 0.58;
        out.push(tx(nid(), e.align === "right" ? e.x - w : e.align === "center" ? e.x - w / 2 : e.x, e.y, e.text, e.color, e.size, e.align, null));
      } else {
        const [x0, y0] = e.pts[0];
        out.push(base({ id: nid(), type: "arrow", x: x0, y: y0, width: Math.max(...e.pts.map((p) => Math.abs(p[0] - x0))), height: Math.max(...e.pts.map((p) => Math.abs(p[1] - y0))), strokeColor: e.color, strokeWidth: e.sw, strokeStyle: e.dash ? "dashed" : "solid", points: e.pts.map(([x, y]) => [x - x0, y - y0]), lastCommittedPoint: null, startBinding: null, endBinding: null, startArrowhead: null, endArrowhead: e.head ? "arrow" : null, roundness: null, elbowed: false }));
      }
    }
    return { type: "excalidraw", version: 2, source: "https://excalidraw.com", elements: out, appState: { gridSize: null, viewBackgroundColor: "#ffffff" }, files: {} };
  }
  // ---------- SVG ----------
  toSvg() {
    const font = fs.readFileSync(new URL("./Excalifont.woff2", import.meta.url)).toString("base64");
    const P = (d, o) => gen.toPaths(d).map((p) => `<path d="${p.d}" stroke="${p.stroke}" stroke-width="${p.strokeWidth}" fill="${p.fill || "none"}"${o?.dash ? ' stroke-dasharray="10 8"' : ""} stroke-linecap="round" stroke-linejoin="round"/>`).join("");
    const rr = (x, y, w, h, r) => `M${x + r} ${y} L${x + w - r} ${y} Q${x + w} ${y} ${x + w} ${y + r} L${x + w} ${y + h - r} Q${x + w} ${y + h} ${x + w - r} ${y + h} L${x + r} ${y + h} Q${x} ${y + h} ${x} ${y + h - r} L${x} ${y + r} Q${x} ${y} ${x + r} ${y} Z`;
    const txt = (cx, y, text, color, size, anchor) => `<text x="${cx}" y="${y}" fill="${color}" font-size="${size}" text-anchor="${anchor}">${text.split("\n").map((l, i) => `<tspan x="${cx}" dy="${i ? size * LH : 0}">${l.replace(/&/g, "&amp;").replace(/</g, "&lt;")}</tspan>`).join("")}</text>`;
    let s = `<svg xmlns="http://www.w3.org/2000/svg" width="${this.w}" height="${this.h}" viewBox="0 0 ${this.w} ${this.h}"><style>@font-face{font-family:Excalifont;src:url(data:font/woff2;base64,${font})}text{font-family:Excalifont,sans-serif;dominant-baseline:text-before-edge}</style><rect width="100%" height="100%" fill="#fff"/>`;
    for (const e of this.els) {
      if (e.k === "rect") {
        s += P(gen.path(rr(e.x, e.y, e.w, e.h, e.r), { stroke: e.stroke, strokeWidth: e.sw, fill: e.fill, fillStyle: "solid", roughness: e.zone ? 0.8 : 1, seed: 7 + e.x }), e);
        if (e.text) { const n = e.text.split("\n").length; s += txt(e.x + e.w / 2, e.y + e.h / 2 - (n * e.size * LH) / 2 + 2, e.text, e.tc, e.size, "middle"); }
      } else if (e.k === "text") {
        s += txt(e.x, e.y, e.text, e.color, e.size, e.align === "right" ? "end" : e.align === "center" ? "middle" : "start");
      } else {
        s += P(gen.linearPath(e.pts, { stroke: e.color, strokeWidth: e.sw, roughness: 0.9, seed: 11 }), e);
        if (e.head) {
          const [x1, y1] = e.pts.at(-2), [x2, y2] = e.pts.at(-1), a = Math.atan2(y2 - y1, x2 - x1), L = 16;
          for (const d of [0.45, -0.45]) s += P(gen.line(x2, y2, x2 - L * Math.cos(a + d), y2 - L * Math.sin(a + d), { stroke: e.color, strokeWidth: e.sw, roughness: 0.6, seed: 3 }));
        }
      }
    }
    return s + "</svg>";
  }
  async save(name, outDir) {
    fs.mkdirSync(outDir, { recursive: true });
    fs.writeFileSync(`${outDir}/${name}.excalidraw`, JSON.stringify(this.toExcalidraw(), null, 1));
    const svg = this.toSvg();
    const req = createRequire(new URL("../../frontend/node_modules/.pnpm/playwright@1.65.1/node_modules/playwright/package.json", import.meta.url));
    const { chromium } = req("playwright");
    const b = await chromium.launch();
    const pg = await b.newPage({ viewport: { width: this.w, height: this.h }, deviceScaleFactor: 1.5 });
    await pg.setContent(`<body style="margin:0">${svg}</body>`);
    await pg.evaluate(() => document.fonts.ready);
    await pg.waitForTimeout(300);
    await pg.screenshot({ path: `${outDir}/${name}.png` });
    await b.close();
  }
}
