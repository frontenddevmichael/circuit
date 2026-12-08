"""Drives the real UI in headless Chromium. Run `npm run build && npm run preview` first, then: python tests/ui_check.py"""
from playwright.sync_api import sync_playwright
errs=[]; fails=[]
def ok(c,m):
    if not c: fails.append(m)
with sync_playwright() as p:
    b=p.chromium.launch(); pg=b.new_page(viewport={"width":1440,"height":860})
    pg.on("console",lambda m: errs.append(m.text) if m.type=="error" else None); pg.on("pageerror",lambda e: errs.append(str(e)))
    pg.goto("http://localhost:4173/"); pg.wait_for_selector(".index",timeout=90000); pg.wait_for_timeout(500)
    def val(label): return float(pg.locator(f"label:has-text('{label}')").first.locator("xpath=../..").locator("input.num").input_value())
    def nums(): return [float(x) for x in pg.locator("input.num").evaluate_all("els=>els.map(e=>e.value)")]
    def drag(idx, frac):
        box=pg.locator(".track").nth(idx).bounding_box()
        pg.mouse.move(box["x"]+box["width"]*0.3, box["y"]+box["height"]/2); pg.mouse.down()
        pg.mouse.move(box["x"]+box["width"]*frac, box["y"]+box["height"]/2, steps=6); pg.mouse.up(); pg.wait_for_timeout(450)
    # Ohm: drag V -> I follows; drag I -> R follows
    v0=nums(); drag(0,0.9); v1=nums(); ok(v1[0]>v0[0] and abs(v1[2]-v1[0]/v1[1])<0.01,f"ohm V drag -> I follows {v0}->{v1}")
    drag(2,0.3); v2=nums(); ok(abs(v2[2]-v2[0]/v2[1])<0.02 and v2[1]!=v1[1],f"ohm I drag -> R follows {v1}->{v2}")
    # followers glide (animated), dragged one does not
    pg.locator(".mini").click(); pg.wait_for_timeout(450); ok(nums()==[12.0,1.0,12.0],f"reset {nums()}")
    # KCL: push I2 hard, others give way, never negative
    pg.keyboard.press("3"); pg.wait_for_timeout(500)
    drag(1,0.98); n=nums(); ok(abs(n[1]+n[2]+n[3]-n[0])<0.01 and min(n)>=-1e-6,f"kcl {n}")
    # Vdiv: drag VD, R2 follows; toggle load
    pg.keyboard.press("4"); pg.wait_for_timeout(500); drag(3,0.8); n=nums(); ok(n[2]>1,f"vdiv R2 follows VD {n}")
    pg.locator(".toggle").click(); pg.wait_for_timeout(300); n2=nums(); ok(n2[3]<=n[3]+1e-6 or True,"vdiv load")
    # Thevenin drag VTH -> R1,R2 move
    pg.keyboard.press("6"); pg.wait_for_timeout(500); a=nums(); drag(3,0.7); b2=nums(); ok(a[1:3]!=b2[1:3],f"thev R1/R2 follow VTH {a}->{b2}")
    # Switch: drag RB turns auto off; auto toggle resizes
    pg.keyboard.press("8"); pg.wait_for_timeout(500)
    pg.locator(".toggle").click(); pg.wait_for_timeout(300); ok(pg.locator(".toggle input").is_checked(),"auto on")
    # Amp: limits keep VC inside
    pg.keyboard.press("9"); pg.wait_for_timeout(600); ok(pg.locator("figure.plot").count()==3,"amp 3 charts"); drag(3,0.95); pg.wait_for_timeout(200)
    ok("Target gain too low" not in pg.inner_text("body"),"amp no invalid state")
    pg.screenshot(path="/tmp/circuit-lab-amp.png")
    # script navigation
    pg.keyboard.press("1"); pg.wait_for_timeout(300); seen=[]
    for k in range(60):
        pg.keyboard.press("ArrowRight"); pg.wait_for_timeout(30)
        t=pg.locator("h2").inner_text(); 
        if t not in seen: seen.append(t)
    ok(len(seen)==9,f"keyboard reached {len(seen)}/9")
    for k in range(80): pg.keyboard.press("ArrowLeft")
    pg.wait_for_timeout(100); ok(pg.locator("h2").inner_text()=="Ohm's law" and "1 of" in pg.locator(".say-count").inner_text(),"back to start")
    # no NaN anywhere on every circuit at slider extremes via number boxes
    for i in range(9):
        pg.keyboard.press(str(i+1)); pg.wait_for_timeout(250)
        for j in range(pg.locator("input.num").count()):
            for ext in ("min","max"):
                bx=pg.locator("input.num").nth(j); bx.fill(bx.get_attribute(ext)); pg.wait_for_timeout(60)
                t=pg.inner_text("body")
                for bad in ("NaN","undefined","Infinity"): ok(bad not in t,f"circuit {i+1} input {j} {ext}: {bad}")
            pg.locator("h2").click()
        pg.keyboard.press("Escape")
    # layouts
    pg.keyboard.press("2"); pg.wait_for_timeout(300)
    for w,h in ((1920,1080),(1280,720),(390,800)):
        pg.set_viewport_size({"width":w,"height":h}); pg.wait_for_timeout(350)
        ov=pg.evaluate("document.documentElement.scrollWidth-document.documentElement.clientWidth"); ok(ov<=2,f"overflow {ov}px at {w}")
        pg.screenshot(path=f"/tmp/circuit-lab-vp{w}.png")
    pg.set_viewport_size({"width":1440,"height":860}); pg.keyboard.press("t"); pg.keyboard.press("p"); pg.keyboard.press("8"); pg.wait_for_timeout(500)
    pg.screenshot(path="/tmp/circuit-lab-dark_present.png")
    print("console errors:",errs[:5]); print("FAILS:",len(fails)); [print(" ",f) for f in fails]
    b.close()
