"""Build every Cú mascot asset (run: EN_OUT=./out python3 build.py)."""
import os, re, sys, subprocess
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from owl import *

ROOT = os.environ.get("EN_OUT", "./mascot-out")
A = f"{ROOT}/assets/mascot"
os.makedirs(A, exist_ok=True)


def w(name, txt):
    txt = re.sub(r"(\d+\.\d{2})\d+", r"\1", txt)   # keep files small: 2 decimals is plenty
    with open(f"{A}/{name}", "w") as f:
        f.write(txt)


# ------------------------------------------------------------ poses
for k in POSES:
    w(f"cu-{k}.svg", pose_svg(k, anim=True))
w("cu-static.svg", pose_svg("idle", anim=False, p="cus"))


def static_owl(p, pose="idle"):
    d, b = pose_parts(pose, p, False)
    return f"<defs>{d}</defs>{b}"


# favicon = face crop, avatar = whole owl on parchment disc
w("favicon.svg",
  f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="84 44 344 344" role="img" aria-label="Cú">'
  f'<rect x="84" y="44" width="344" height="344" rx="68" fill="{PAL["sky"]}"/>{static_owl("cuf")}</svg>')
w("avatar.svg",
  f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512" role="img" aria-label="Cú">'
  f'<circle cx="256" cy="256" r="256" fill="{PAL["parch"]}"/>'
  f'<g transform="translate(256 262) scale(1.0) translate(-256 -286)">{static_owl("cua")}</g></svg>')

# ------------------------------------------------------------ banner
THEMES = {
    "light": dict(bg="#FBF1DA", fg="#2A1A12", sub="#5E4632", chip="#FFFFFF", line="#E3CC9E", ok="#1F6F6B", icon="#B3262E"),
    "dark":  dict(bg="#1D2440", fg="#F8EBCD", sub="#C9BFA6", chip="#2B3560", line="#3F4B7E", ok="#4FC3B8", icon="#F4B63B"),
}
TXT = {
    "en": dict(title="Labor Law Assistant",
               tag=["Question answering over Vietnamese labor law,", "with citations down to the Article and Clause."],
               note="For reference only, not legal advice.",
               chips=["Labor Code", "Implementing decrees", "Social Insurance Law", "Employment Law"]),
    "vi": dict(title="Trợ lý Luật Lao động",
               tag=["Hỏi đáp luật lao động Việt Nam,", "trích dẫn đến từng Điều, Khoản."],
               note="Chỉ để tham khảo, không phải tư vấn pháp lý.",
               chips=["Bộ luật Lao động", "Nghị định hướng dẫn", "Luật Bảo hiểm xã hội", "Luật Việc làm"]),
}


def chips_svg(t, labels, x0, y0, W, hgt=52, gap=16, fs=21, anim=True, horizontal=False):
    out, x, y = "", x0, y0
    for i, lab in enumerate(labels):
        d, tw = text_path(INTER_B, lab, fs)
        cw = tw + 52 + 54 if not horizontal else tw + 46 + 48
        if not horizontal:
            cw = W
        d, tw = text_path(INTER_B, lab, fs, x + 52, y + hgt / 2 + fs * .36)
        ic = (f'<rect x="{x+16}" y="{y+hgt/2-14}" width="22" height="28" rx="4" fill="{t["icon"]}"/>'
              f'<path d="M{x+21},{y+hgt/2-6} h12 M{x+21},{y+hgt/2+1} h12 M{x+21},{y+hgt/2+8} h8" stroke="#fff" stroke-width="2.6" stroke-linecap="round"/>')
        ck = (f'<circle cx="{x+cw-24}" cy="{y+hgt/2}" r="11" fill="{t["ok"]}"/>'
              f'<path d="M{x+cw-29},{y+hgt/2} l4,4 l8,-9" stroke="#fff" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" fill="none"/>')
        out += (f'<g class="bn-ch bn-ch{i}"><rect x="{x}" y="{y}" width="{cw:.0f}" height="{hgt}" rx="15" fill="{t["chip"]}" stroke="{t["line"]}" stroke-width="2.5"/>'
                f'{ic}<path d="{d}" fill="{t["fg"]}"/>{ck}</g>')
        if horizontal:
            x += cw + gap
        else:
            y += hgt + gap
    return out


def banner(theme, lang, W=1280, H=320, big=False, anim=True):
    t, tx_ = THEMES[theme], TXT[lang]
    S = .70 if not big else 1.12
    ox = 40 if not big else 40
    oy = 18 if not big else 48
    tx = 300 if not big else 470
    fs_t = 50 if not big else 64
    fs_tag = 22 if not big else 28
    fs_note = 17 if not big else 24
    yt = 128 if not big else 180
    d_title, _ = text_path(INTER_XB, tx_["title"], fs_t, tx, yt)
    d_t1, _ = text_path(INTER_M, tx_["tag"][0], fs_tag, tx + 2, yt + (46 if not big else 64))
    d_t2, _ = text_path(INTER_M, tx_["tag"][1], fs_tag, tx + 2, yt + (46 if not big else 64) + fs_tag * 1.45)
    d_n, _ = text_path(INTER_M, tx_["note"], fs_note, tx + 2, yt + (46 if not big else 64) + fs_tag * 1.45 + (50 if not big else 66))
    dd, st = pose_parts("idle", "bn", anim)
    css_ = css("bn", "idle") if anim else ""
    css_ += """
@keyframes bn-in{0%{transform:translateX(46px);opacity:0}9%,80%{transform:none;opacity:1}90%,100%{transform:translateX(-30px);opacity:0}}
.bn-ch{animation:bn-in 8s ease-out infinite}.bn-ch1{animation-delay:.5s}.bn-ch2{animation-delay:1s}.bn-ch3{animation-delay:1.5s}
""" if anim else ""
    if not big:
        chips = chips_svg(t, tx_["chips"], 900, 36, 340, anim=anim)
    else:
        c = tx_["chips"]
        chips = (chips_svg(t, c[:2], 470, 420, 0, hgt=54, gap=16, fs=20, horizontal=True, anim=False) +
                 chips_svg(t, c[2:], 470, 490, 0, hgt=54, gap=16, fs=20, horizontal=True, anim=False))
    title = {"en": "Labor Law Assistant — Vietnamese labor-law Q&amp;A with citations",
             "vi": "Trợ lý Luật Lao động — hỏi đáp luật lao động kèm trích dẫn"}[lang]
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="{title}">'
            f'<title>{title}</title><style>{css_}</style>'
            f'<rect width="{W}" height="{H}" rx="{28 if not big else 0}" fill="{t["bg"]}"/>'
            f'<g transform="translate({ox - 104 * S:.1f},{oy - 78 * S:.1f}) scale({S})"><defs>{dd}</defs><g>{st and ""}</g>'
            f'{pose_parts("idle", "bn", anim)[1]}</g>'
            f'<path d="{d_title}" fill="{t["fg"]}"/><path d="{d_t1}" fill="{t["sub"]}"/><path d="{d_t2}" fill="{t["sub"]}"/>'
            f'<path d="{d_n}" fill="{t["sub"]}" opacity=".8"/>{chips}</svg>')


for th in THEMES:
    for lg in TXT:
        w(f"banner-{th}-{lg}.svg", banner(th, lg))
w("social-preview.svg", banner("light", "vi", W=1280, H=640, big=True, anim=False))


# ------------------------------------------------------------ PNG
def png(svg, out, size=None, w_=None):
    cmd = ["rsvg-convert", f"{A}/{svg}", "-o", f"{A}/{out}"]
    if size: cmd += ["-w", str(size), "-h", str(size)]
    if w_: cmd += ["-w", str(w_)]
    subprocess.run(cmd, check=True)


png("social-preview.svg", "social-preview.png", w_=1280)
png("avatar.svg", "avatar-512.png", size=512)
png("cu-static.svg", "cu-static-512.png", size=512)
for s in (16, 32, 48, 180, 192, 512):
    png("favicon.svg", f"favicon-{s}.png", size=s)
subprocess.run(["convert", f"{A}/favicon-16.png", f"{A}/favicon-32.png", f"{A}/favicon-48.png", f"{A}/favicon.ico"], check=True)
print("assets ok:", len(os.listdir(A)))
