import sys, os, asyncio
from playwright.sync_api import sync_playwright
svg, outdir, loop, fps, size, bg = sys.argv[1], sys.argv[2], float(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5]), sys.argv[6]
os.makedirs(outdir, exist_ok=True)
n = int(loop*fps)
with sync_playwright() as p:
    b = p.chromium.launch(args=["--no-sandbox"])
    pg = b.new_page(viewport={"width":size,"height":size})
    pg.set_content(f'<body style="margin:0;background:{bg}"><img id=i src="file://{svg}" width={size} height={size}></body>')
    pg.goto("file://"+svg)
    pg.add_style_tag(content=f"html{{background:{bg}}}svg{{width:{size}px;height:{size}px}}") if False else None
    pg.evaluate(f"document.documentElement.style.background='{bg}'")
    pg.wait_for_timeout(200)
    for i in range(n):
        t = i/fps*1000
        pg.evaluate("t=>document.getAnimations().forEach(a=>{a.pause();a.currentTime=t})", t)
        pg.screenshot(path=f"{outdir}/f{i:03d}.png", clip={"x":0,"y":0,"width":size,"height":size})
    b.close()
print("frames", n)
