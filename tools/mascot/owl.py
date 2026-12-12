"""Cú (owl) mascot — parametric SVG builder for vn-labor-law-rag.

Front-facing owl standing on two law books. 512x512 box.
Poses: hello, idle, search, cite, unsure, sleep, guard.
"""
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen

INTER_XB = "/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf"
INTER_B = "/usr/share/fonts/opentype/inter/Inter-Bold.otf"
INTER_M = "/usr/share/fonts/opentype/inter/Inter-Medium.otf"
_f = {}


def text_path(font, text, size, x=0, y=0, tracking=0.0):
    f = _f.setdefault(font, TTFont(font))
    gs, cmap, hmtx = f.getGlyphSet(), f.getBestCmap(), f["hmtx"]
    s = size / f["head"].unitsPerEm
    pen, cx = SVGPathPen(gs), x
    for ch in text:
        g = cmap[ord(ch)]
        gs[g].draw(TransformPen(pen, (s, 0, 0, -s, cx, y)))
        cx += hmtx[g][0] * s + tracking * size
    return pen.getCommands(), cx - x


PAL = dict(
    brown="#7B4A2B", brownD="#4F301C", brownL="#A06A3E",
    cream="#F8EBCD", creamD="#E3CC9E",
    gold="#F4B63B", goldD="#D98C1C",
    beak="#E5822B",
    red="#B3262E", redD="#861B22",
    pine="#1F6F6B", pineD="#14504D",
    ink="#2A1A12", night="#1D2440", parch="#F3E4C4", sky="#FBF1DA",
    zed="#6B7DB8",
)
P_ = PAL

BODY = ("M256,112 C344,112 394,178 394,262 C394,346 338,392 256,392 "
        "C174,392 118,346 118,262 C118,178 168,112 256,112 Z")
TUFT_L = "M150,168 C140,128 136,100 128,78 C170,92 204,114 222,136 Z"
TUFT_R = "M362,168 C372,128 376,100 384,78 C342,92 308,114 290,136 Z"
WING = "M150,204 C104,232 96,328 138,386 C168,372 182,324 176,252 Z"
SHOULDER = {"l": (150, 222), "r": (362, 222)}
EYE_C = (256, 228)
FEET_ORIGIN = (256, 392)


# --------------------------------------------------------------- CSS
def css(p, pose):
    ease = "cubic-bezier(.45,0,.55,1)"
    base = f"""
.{p}-owl{{transform-origin:256px 392px}}
.{p}-eye{{transform-origin:256px 228px}}
.{p}-tl{{transform-origin:186px 150px}}.{p}-tr{{transform-origin:326px 150px}}
.{p}-wl{{transform-origin:150px 222px}}.{p}-wr{{transform-origin:362px 222px}}
.{p}-brow{{transform-origin:256px 190px}}
@keyframes {p}-blink{{0%,90%,100%{{transform:scaleY(1)}}94%{{transform:scaleY(.08)}}}}
@keyframes {p}-twl{{0%,84%,100%{{transform:rotate(0)}}88%{{transform:rotate(-9deg)}}93%{{transform:rotate(4deg)}}}}
@keyframes {p}-twr{{0%,70%,100%{{transform:rotate(0)}}74%{{transform:rotate(9deg)}}79%{{transform:rotate(-4deg)}}}}
@keyframes {p}-breath{{0%,100%{{transform:scale(1)}}50%{{transform:scale(1.02,1.03)}}}}
@keyframes {p}-pop{{0%{{transform:scale(0)}}10%{{transform:scale(1.14)}}16%,78%{{transform:scale(1)}}88%,100%{{transform:scale(0)}}}}
@keyframes {p}-float{{0%,100%{{transform:translateY(0)}}50%{{transform:translateY(-5px)}}}}
@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}
"""
    blink = f".{p}-eye{{animation:{p}-blink 4.8s infinite}}"
    tufts = (f".{p}-tl{{animation:{p}-twl 4.8s infinite}}.{p}-tr{{animation:{p}-twr 4.8s infinite}}")
    if pose == "idle":   # reading: pupils sweep left-right, soft breathing
        return base + f"""
@keyframes {p}-read{{0%,8%{{transform:translateX(-9px)}}46%,54%{{transform:translateX(9px)}}92%,100%{{transform:translateX(-9px)}}}}
@keyframes {p}-tilt{{0%,100%{{transform:rotate(-1.5deg)}}50%{{transform:rotate(1.5deg)}}}}
.{p}-pu{{animation:{p}-read 4.8s {ease} infinite}}
.{p}-owl{{animation:{p}-tilt 4.8s {ease} infinite}}
{blink}{tufts}"""
    if pose == "hello":
        return base + f"""
@keyframes {p}-wave{{0%,100%{{transform:rotate(-124deg)}}50%{{transform:rotate(-146deg)}}}}
@keyframes {p}-hop{{0%,100%{{transform:translateY(0)}}50%{{transform:translateY(-4px)}}}}
.{p}-wr{{animation:{p}-wave .6s {ease} infinite}}
.{p}-owl{{animation:{p}-hop 2.4s {ease} infinite}}
.{p}-bub{{animation:{p}-pop 4.8s infinite;transform-origin:110px 94px}}
{blink}{tufts}"""
    if pose == "search":
        return base + f"""
@keyframes {p}-sweep{{0%,100%{{transform:rotate(-20deg)}}50%{{transform:rotate(-40deg)}}}}
@keyframes {p}-look{{0%,100%{{transform:translate(4px,6px)}}50%{{transform:translate(10px,2px)}}}}
@keyframes {p}-glint{{0%,100%{{opacity:.2}}50%{{opacity:.9}}}}
.{p}-wr{{animation:{p}-sweep 1.6s {ease} infinite}}
.{p}-pu{{animation:{p}-look 1.6s {ease} infinite}}
.{p}-gl{{animation:{p}-glint 1.6s ease-in-out infinite}}
{blink}{tufts}"""
    if pose == "cite":
        return base + f"""
@keyframes {p}-bob{{0%,100%{{transform:translateY(0)}}50%{{transform:translateY(-5px)}}}}
.{p}-owl{{animation:{p}-bob 1.2s {ease} infinite}}
.{p}-c1{{animation:{p}-pop 4.8s infinite}}
.{p}-c2{{animation:{p}-pop 4.8s .5s infinite}}
.{p}-c3{{animation:{p}-pop 4.8s 1s infinite}}
{tufts}"""
    if pose == "unsure":
        return base + f"""
@keyframes {p}-tilt{{0%,100%{{transform:rotate(-4deg)}}50%{{transform:rotate(4deg)}}}}
@keyframes {p}-shrug{{0%,100%{{transform:translateY(0)}}50%{{transform:translateY(-6px)}}}}
@keyframes {p}-brow{{0%,100%{{transform:translateY(-8px)}}50%{{transform:translateY(-12px)}}}}
.{p}-owl{{animation:{p}-tilt 4.8s {ease} infinite}}
.{p}-q{{animation:{p}-float 2.4s {ease} infinite}}
.{p}-brow{{animation:{p}-brow 4.8s {ease} infinite}}
{blink}{tufts}"""
    if pose == "sleep":
        return base + f"""
@keyframes {p}-z{{0%{{transform:translate(0,12px) scale(.6);opacity:0}}25%{{opacity:1}}100%{{transform:translate(16px,-42px) scale(1);opacity:0}}}}
@keyframes {p}-tw{{0%,100%{{transform:scale(.4);opacity:.3}}50%{{transform:scale(1);opacity:1}}}}
.{p}-owl{{animation:{p}-breath 3s {ease} infinite}}
.{p}-z1,.{p}-z2,.{p}-z3{{animation:{p}-z 3s ease-out infinite;opacity:0}}
.{p}-z2{{animation-delay:1s}}.{p}-z3{{animation-delay:2s}}
.{p}-st1,.{p}-st2{{transform-box:fill-box;transform-origin:center;animation:{p}-tw 3s ease-in-out infinite}}
.{p}-st2{{animation-delay:1.5s}}"""
    if pose == "guard":
        return base + f"""
@keyframes {p}-pulse{{0%,100%{{transform:scale(1)}}50%{{transform:scale(1.07)}}}}
@keyframes {p}-ring{{0%{{transform:scale(.8);opacity:.7}}100%{{transform:scale(1.9);opacity:0}}}}
@keyframes {p}-nod{{0%,100%{{transform:translateY(0)}}50%{{transform:translateY(2px)}}}}
.{p}-sh{{transform-origin:256px 336px;animation:{p}-pulse 1.2s {ease} infinite}}
.{p}-rg{{transform-origin:256px 336px;animation:{p}-ring 1.2s ease-out infinite}}
.{p}-owl{{animation:{p}-nod 1.2s {ease} infinite}}
{tufts}"""
    raise ValueError(pose)


# --------------------------------------------------------------- parts
def tf(anim, angle, cx, cy):
    # animated svgs use CSS (origin comes from the class); static ones use the attribute with its own pivot
    return f'style="transform:rotate({angle}deg)"' if anim else f'transform="rotate({angle} {cx} {cy})"'


def wing(p, side, angle, extra="", anim=True):
    sx, sy = SHOULDER[side]
    mirror = 'transform="translate(512 0) scale(-1 1)"' if side == "r" else ""
    inner = (f'<g {mirror}><path d="{WING}" fill="{P_["brownD"]}"/>'
             f'<path d="M150,226 C122,262 118,330 138,370" stroke="{P_["brown"]}" stroke-width="5" '
             f'stroke-linecap="round" fill="none" opacity=".7"/>'
             f'<ellipse cx="130" cy="290" rx="7" ry="3.6" transform="rotate(-70 130 290)" fill="{P_["cream"]}"/>'
             f'<ellipse cx="138" cy="326" rx="7" ry="3.6" transform="rotate(-70 138 326)" fill="{P_["cream"]}"/>'
             f'<ellipse cx="150" cy="358" rx="7" ry="3.6" transform="rotate(-70 150 358)" fill="{P_["cream"]}"/></g>')
    return (f'<g class="{p}-w{side}" {tf(anim, angle, sx, sy)}>{inner}{extra}</g>')


def tufts(p, droop=0, anim=True):
    return (f'<g class="{p}-tl" {tf(anim, droop, 186, 150)}><path d="{TUFT_L}" fill="{P_["brownD"]}"/>'
            f'<path d="M146,160 C142,132 138,112 134,96 C158,108 180,122 196,138 Z" fill="{P_["brown"]}"/></g>'
            f'<g class="{p}-tr" {tf(anim, -droop, 326, 150)}><path d="{TUFT_R}" fill="{P_["brownD"]}"/>'
            f'<path d="M366,160 C370,132 374,112 378,96 C354,108 332,122 316,138 Z" fill="{P_["brown"]}"/></g>')


def body_parts(p):
    chev = ""
    for x, y in [(256, 296), (220, 314), (292, 314), (256, 334), (220, 354), (292, 354)]:
        chev += f'<path d="M{x-12},{y-8} l12,10 l12,-10" stroke="{P_["creamD"]}" stroke-width="5" stroke-linecap="round" stroke-linejoin="round" fill="none"/>'
    return (f'<path d="{BODY}" fill="{P_["brown"]}"/>'
            f'<path d="M180,150 Q256,126 332,150" stroke="{P_["brownL"]}" stroke-width="8" stroke-linecap="round" fill="none" opacity=".55"/>'
            f'<ellipse cx="256" cy="322" rx="92" ry="74" fill="{P_["cream"]}"/>{chev}')


def face(p):
    return (f'<circle cx="206" cy="228" r="68" fill="{P_["creamD"]}"/><circle cx="306" cy="228" r="68" fill="{P_["creamD"]}"/>'
            f'<ellipse cx="256" cy="238" rx="74" ry="50" fill="{P_["creamD"]}"/>'
            f'<circle cx="206" cy="228" r="63" fill="{P_["cream"]}"/><circle cx="306" cy="228" r="63" fill="{P_["cream"]}"/>'
            f'<ellipse cx="256" cy="238" rx="72" ry="46" fill="{P_["cream"]}"/>')


def brows(p, shift=0):
    return (f'<g class="{p}-brow" transform="translate(0 {shift})">'
            f'<path d="M156,188 Q196,160 250,184" stroke="{P_["brownD"]}" stroke-width="10" stroke-linecap="round" fill="none"/>'
            f'<path d="M356,188 Q316,160 262,184" stroke="{P_["brownD"]}" stroke-width="10" stroke-linecap="round" fill="none"/></g>')


def eyes(p, style, dx=0, dy=0, uid=""):
    out = ""
    for k, cx in (("l", 206), ("r", 306)):
        cy = 228
        if style in ("open", "stern", "up", "side"):
            lid = ""
            if style == "stern":
                pts = ([(cx-46, cy-46), (cx+46, cy-46), (cx+46, cy-6), (cx-46, cy-26)] if k == "l"
                       else [(cx-46, cy-46), (cx+46, cy-46), (cx+46, cy-26), (cx-46, cy-6)])
                lid = (f'<clipPath id="{p}-lc{k}"><circle cx="{cx}" cy="{cy}" r="41"/></clipPath>'
                       f'<g clip-path="url(#{p}-lc{k})"><polygon points="{" ".join(f"{a},{b}" for a, b in pts)}" fill="{P_["brown"]}"/></g>')
            out += (f'<circle cx="{cx}" cy="{cy}" r="38" fill="{P_["gold"]}" stroke="{P_["goldD"]}" stroke-width="5"/>'
                    f'<g class="{p}-pu" transform="translate({dx} {dy})">'
                    f'<circle cx="{cx}" cy="{cy}" r="20" fill="{P_["ink"]}"/>'
                    f'<circle cx="{cx+9}" cy="{cy-10}" r="8" fill="#fff"/><circle cx="{cx-9}" cy="{cy+10}" r="3.6" fill="#fff"/></g>{lid}')
        elif style == "happy":
            out += (f'<path d="M{cx-30},{cy+10} Q{cx},{cy-32} {cx+30},{cy+10}" stroke="{P_["ink"]}" stroke-width="10" '
                    f'stroke-linecap="round" fill="none"/>')
        elif style == "sleep":
            out += (f'<path d="M{cx-30},{cy-6} Q{cx},{cy+26} {cx+30},{cy-6}" stroke="{P_["ink"]}" stroke-width="9" '
                    f'stroke-linecap="round" fill="none"/>')
    cls = "" if style in ("happy", "sleep") else f' class="{p}-eye"'
    return f'<g{cls}>{out}</g>'


def glasses(p):
    g = P_["brownD"]
    return (f'<circle cx="206" cy="228" r="49" fill="#fff" fill-opacity=".10" stroke="{g}" stroke-width="6"/>'
            f'<circle cx="306" cy="228" r="49" fill="#fff" fill-opacity=".10" stroke="{g}" stroke-width="6"/>'
            f'<path d="M253,222 Q256,216 259,222" stroke="{g}" stroke-width="6" stroke-linecap="round" fill="none"/>'
            f'<path d="M157,226 L138,216 M355,226 L374,216" stroke="{g}" stroke-width="6" stroke-linecap="round"/>'
            f'<path d="M180,206 Q192,196 206,194" stroke="#fff" stroke-opacity=".55" stroke-width="5" stroke-linecap="round" fill="none"/>'
            f'<path d="M280,206 Q292,196 306,194" stroke="#fff" stroke-opacity=".55" stroke-width="5" stroke-linecap="round" fill="none"/>')


def beak():
    return (f'<path d="M241,246 Q256,238 271,246 Q264,270 256,288 Q248,270 241,246 Z" fill="{P_["beak"]}"/>'
            f'<path d="M248,252 Q256,248 264,252" stroke="#fff" stroke-opacity=".5" stroke-width="3" stroke-linecap="round" fill="none"/>')


def books():
    r, rd, pi, pid, g = P_["red"], P_["redD"], P_["pine"], P_["pineD"], P_["gold"]
    return (
        f'<rect x="104" y="430" width="304" height="52" rx="10" fill="{r}"/>'
        f'<rect x="104" y="470" width="304" height="12" rx="6" fill="{rd}"/>'
        f'<rect x="128" y="430" width="10" height="52" fill="{g}"/><rect x="374" y="430" width="10" height="52" fill="{g}"/>'
        f'<rect x="222" y="440" width="68" height="26" rx="5" fill="{P_["cream"]}"/>'
        f'<path d="M234,449 H278 M234,457 H262" stroke="{rd}" stroke-width="4" stroke-linecap="round"/>'
        f'<rect x="132" y="386" width="248" height="46" rx="9" fill="{pi}"/>'
        f'<rect x="132" y="422" width="248" height="10" rx="5" fill="{pid}"/>'
        f'<rect x="154" y="386" width="9" height="46" fill="{g}"/><rect x="349" y="386" width="9" height="46" fill="{g}"/>'
        f'<circle cx="256" cy="409" r="9" fill="{g}"/><path d="M251,409 H261 M256,404 V414" stroke="{pid}" stroke-width="3" stroke-linecap="round"/>')


def feet():
    s = f'stroke="{P_["beak"]}" stroke-width="8" stroke-linecap="round" stroke-linejoin="round" fill="none"'
    return (f'<path d="M214,382 L214,392 M200,394 Q214,388 228,394 M204,396 L196,400 M224,396 L232,400" {s}/>'
            f'<path d="M298,382 L298,392 M284,394 Q298,388 312,394 M288,396 L280,400 M308,396 L316,400" {s}/>')


# --------------------------------------------------------------- props
def speech(p, text="Xin chào!"):
    d, w = text_path(INTER_B, text, 30)
    d, w = text_path(INTER_B, text, 30, 110 - w / 2, 72)
    return (f'<g class="{p}-bub"><path d="M42,30 H178 Q196,30 196,48 V76 Q196,94 178,94 H168 L186,130 L140,94 H42 '
            f'Q24,94 24,76 V48 Q24,30 42,30 Z" fill="{P_["cream"]}" stroke="{P_["brown"]}" stroke-width="4" stroke-linejoin="round"/>'
            f'<path d="{d}" fill="{P_["brownD"]}"/></g>')


def qbubble(p):
    d, w = text_path(INTER_XB, "?", 64)
    d, w = text_path(INTER_XB, "?", 64, 450 - w / 2, 88)
    return (f'<g class="{p}-q"><circle cx="394" cy="140" r="6" fill="{P_["cream"]}" stroke="{P_["brown"]}" stroke-width="4"/>'
            f'<circle cx="404" cy="122" r="9" fill="{P_["cream"]}" stroke="{P_["brown"]}" stroke-width="4"/>'
            f'<path d="M396,64 Q394,28 428,28 Q444,10 470,24 Q500,26 498,58 Q504,90 474,96 Q456,112 436,98 Q404,108 396,64 Z" '
            f'fill="{P_["cream"]}" stroke="{P_["brown"]}" stroke-width="4" stroke-linejoin="round"/>'
            f'<path d="{d}" fill="{P_["brownD"]}"/></g>')


def chip(p, cls, text, x, y, fill, fg="#fff"):
    d, w = text_path(INTER_B, text, 22)
    W = w + 32
    d, w = text_path(INTER_B, text, 22, x + 16, y + 30)
    cx, cy = x + W / 2, y + 22
    return (f'<g class="{cls}" style="transform-origin:{cx:.0f}px {cy:.0f}px"><rect x="{x}" y="{y}" width="{W:.0f}" height="44" rx="13" fill="{fill}"/>'
            f'<path d="{d}" fill="{fg}"/></g>')


def open_book(p):
    cr, cd, r = P_["cream"], P_["creamD"], P_["red"]
    lines = "".join(f'<path d="M{a},{y} H{b}" stroke="{cd}" stroke-width="4" stroke-linecap="round"/>'
                    for a, b, y in [(184, 238, 346), (184, 232, 358), (274, 328, 346), (274, 322, 358)])
    return (f'<path d="M164,330 Q212,314 256,336 V386 Q212,366 164,382 Z" fill="{cr}" stroke="{cd}" stroke-width="3" stroke-linejoin="round"/>'
            f'<path d="M348,330 Q300,314 256,336 V386 Q300,366 348,382 Z" fill="{cr}" stroke="{cd}" stroke-width="3" stroke-linejoin="round"/>'
            f'{lines}<path d="M250,332 H262 V388 L256,380 L250,388 Z" fill="{r}"/>')


def magnifier():
    # drawn in the unrotated frame of the right wing (arm hanging down)
    return (f'<path d="M394,364 L372,390" stroke="{P_["brownD"]}" stroke-width="12" stroke-linecap="round"/>'
            f'<circle cx="412" cy="338" r="36" fill="#BFE8E4" fill-opacity=".55" stroke="{P_["goldD"]}" stroke-width="9"/>'
            f'<path class="__GL__" d="M394,326 Q400,314 412,311" stroke="#fff" stroke-width="6" stroke-linecap="round" fill="none"/>')


def shield(p):
    return (f'<g class="{p}-rg"><path d="M256,282 L318,300 V342 Q318,376 256,386 Q194,376 194,342 V300 Z" fill="none" stroke="{P_["red"]}" stroke-width="6"/></g>'
            f'<g class="{p}-sh"><path d="M256,282 L318,300 V342 Q318,376 256,386 Q194,376 194,342 V300 Z" fill="{P_["red"]}" stroke="{P_["gold"]}" stroke-width="7" stroke-linejoin="round"/>'
            f'<path d="M256,304 V340" stroke="{P_["cream"]}" stroke-width="12" stroke-linecap="round"/><circle cx="256" cy="360" r="7" fill="{P_["cream"]}"/></g>')


def moon_stars(p):
    return (f'<mask id="{p}-mk"><rect width="512" height="512" fill="#fff"/><circle cx="116" cy="76" r="34" fill="#000"/></mask>'
            f'<circle cx="92" cy="86" r="40" fill="{P_["gold"]}" mask="url(#{p}-mk)"/>'
            f'<g transform="translate(176 70)"><path class="{p}-st1" d="M0,-12 Q2,-2 12,0 Q2,2 0,12 Q-2,2 -12,0 Q-2,-2 0,-12Z" fill="{P_["gold"]}"/></g>'
            f'<g transform="translate(60 170)"><path class="{p}-st2" d="M0,-9 Q2,-2 9,0 Q2,2 0,9 Q-2,2 -9,0 Q-2,-2 0,-9Z" fill="{P_["gold"]}"/></g>')


def zed(x, y, s, cls):
    return (f'<g transform="translate({x},{y}) scale({s})"><path class="{cls}" d="M-10,-10 H10 L-10,10 H10" stroke="{P_["zed"]}" '
            f'stroke-width="6" stroke-linecap="round" stroke-linejoin="round" fill="none"/></g>')


# --------------------------------------------------------------- poses
POSES = {
    "hello":  ("Cú saying hello", "Cú the owl waves a wing and says 'Xin chào!' — empty chat / first screen.", 4.8),
    "idle":   ("Cú reading", "Cú the owl reading, eyes sweeping side to side — ready, waiting for a question.", 4.8),
    "search": ("Cú searching", "Cú the owl sweeping a magnifier — retrieval and reranking in progress.", 3.2),
    "cite":   ("Cú citing", "Cú the owl holding an open book, citation chips popping up — answer with Điều/Khoản sources.", 4.8),
    "unsure": ("Cú unsure", "Cú the owl shrugging under a question mark — low retrieval confidence, honest refusal.", 3.6),
    "sleep":  ("Cú sleeping", "Cú the owl asleep under the moon — offline mode, the self-hosted model is off.", 6.0),
    "guard":  ("Cú on guard", "Cú the owl holding a red shield — prompt injection, PII or rate limit blocked.", 2.4),
}


def pose_parts(pose, p, anim=True):
    """returns (defs, body)"""
    defs, front, mid, lw, rw = "", "", "", 0, 0
    eye, dx, dy, bshift, droop = "open", 0, 0, 0, 0
    if pose == "idle":
        pass
    elif pose == "hello":
        rw = -124
        front = speech(p)
    elif pose == "search":
        rw = -30
        eye, dx, dy = "side", 6, 4
    elif pose == "cite":
        eye = "happy"
        front = (chip(p, f"{p}-c1", "Điều 1", 14, 100, P_["red"]) + chip(p, f"{p}-c2", "Khoản 2", 392, 104, P_["pine"]) +
                 chip(p, f"{p}-c3", "Điểm a", 404, 168, P_["goldD"], "#fff"))
    elif pose == "unsure":
        lw, rw, eye, dx, dy, bshift = 50, -50, "up", -7, -8, -8
        front = qbubble(p)
    elif pose == "sleep":
        eye, droop = "sleep", 14
    elif pose == "guard":
        lw, rw, eye, bshift = 14, -14, "stern", 6
    # wings
    extra_r = magnifier().replace("__GL__", f"{p}-gl") if pose == "search" else ""
    wl = wing(p, "l", lw, anim=anim)
    wr = wing(p, "r", rw, extra_r, anim=anim)
    parts = (tufts(p, droop, anim) + body_parts(p) + wl + wr + face(p) + eyes(p, eye, dx, dy) + glasses(p) +
             brows(p, bshift) + beak() + books() + feet())
    if pose == "cite":
        parts += open_book(p)
    if pose == "guard":
        parts += shield(p)
    if pose == "sleep":
        front = (moon_stars(p) + zed(404, 150, 1.4, f"{p}-z1") + zed(436, 112, 1.05, f"{p}-z2") + zed(460, 80, .8, f"{p}-z3"))
    body = f'<g class="{p}-owl">{parts}</g>{front}'
    return defs, body


def pose_svg(pose, anim=True, p=None, size=512, bg=None, standalone=True):
    p = p or f"cu{pose[:2]}"
    title, desc, _ = POSES[pose]
    defs, body = pose_parts(pose, p, anim)
    style = f"<style>{css(p, pose)}</style>" if anim else ""
    bgr = f'<rect width="512" height="512" fill="{bg}"/>' if bg else ""
    if not standalone:
        return f"<defs>{defs}</defs>{bgr}{body}", style
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512" width="{size}" height="{size}" role="img" '
            f'aria-labelledby="{p}-t {p}-d"><title id="{p}-t">{title}</title><desc id="{p}-d">{desc}</desc>'
            f'{style}<defs>{defs}</defs>{bgr}{body}</svg>')
