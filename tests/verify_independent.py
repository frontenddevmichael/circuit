import sys, json, math, random
import numpy as np
sys.path.insert(0, "python")  # run from the project root; needs numpy
import circuits as c
random.seed(7)
bad = []; n = 0
def chk(name, got, ref, tol=1e-6):
    global n; n += 1
    if not (abs(got - ref) <= tol * max(1, abs(ref))): bad.append(f"{name}: got {got} ref {ref}")
def V(r, label): return next(x["value"] for x in r["values"] if x["label"] == label)

def mna(nodes, res, vsrc=(), isrc=()):
    """Independent solver. res=[(a,b,R)], vsrc=[(a,b,V)] (a positive), isrc=[(a,b,I)] current a->b inside source. node 0 = ground."""
    m = len(nodes) - 1; k = len(vsrc); A = np.zeros((m + k, m + k)); z = np.zeros(m + k)
    idx = {nd: i for i, nd in enumerate(n_ for n_ in nodes if n_ != 0)}
    for a, b, R in res:
        g = 1 / R
        for p, q in ((a, a), (b, b)):
            if p in idx: A[idx[p], idx[q]] += g
        if a in idx and b in idx: A[idx[a], idx[b]] -= g; A[idx[b], idx[a]] -= g
    for j, (a, b, v) in enumerate(vsrc):
        if a in idx: A[idx[a], m + j] += 1; A[m + j, idx[a]] += 1
        if b in idx: A[idx[b], m + j] -= 1; A[m + j, idx[b]] -= 1
        z[m + j] = v
    for a, b, i in isrc:
        if a in idx: z[idx[a]] -= i
        if b in idx: z[idx[b]] += i
    s = np.linalg.solve(A, z); return {nd: (s[idx[nd]] if nd in idx else 0.0) for nd in nodes}

def rnd(sp, keys=None):
    return {i["key"]: (random.random() < .5 if i["type"] == "toggle" else random.uniform(i["min"], i["max"])) for i in sp["inputs"]}
specs = {s["id"]: s for s in c.specs()}
def rows(r, ci): return r["charts"][ci]["rows"]

for t in range(300):
    # Ohm
    p = rnd(specs["ohm"]); r = c.compute("ohm", p); R = p["R"] * 1e3
    chk("ohm I", V(r, "Current I"), p["V"] / R * 1e3)
    for row in rows(r, 0):
        chk("ohm b", row["b"], row["x"] / R * 1e3, 1e-5); chk("ohm a", row["a"], row["x"] / (R / 2) * 1e3, 1e-5)
    # KVL via MNA
    p = rnd(specs["kvl"]); r = c.compute("kvl", p); R1, R2 = p["R1"] * 1e3, p["R2"] * 1e3
    s = mna([0, 1, 2], [(1, 2, R1), (2, 0, R2)], vsrc=[(1, 0, p["V"])])
    chk("kvl VR1", V(r, "VR1"), s[1] - s[2]); chk("kvl VR2", V(r, "VR2"), s[2]); chk("kvl sum", V(r, "VR1 + VR2"), p["V"])
    for row in rows(r, 1): chk("kvl sweep", row["VR2"], row["x"] * R2 / (R1 + R2), 1e-5)
    # KCL
    p = rnd(specs["kcl"]); r = c.compute("kcl", p); chk("kcl", V(r, "I4"), p["Iin"] - p["I2"] - p["I3"])
    # voltage divider
    p = rnd(specs["vdiv"]); r = c.compute("vdiv", p); R1, R2, RL = p["R1"] * 1e3, p["R2"] * 1e3, p["RL"] * 1e3
    res = [(1, 2, R1), (2, 0, R2)] + ([(2, 0, RL)] if p["loaded"] else [])
    chk("vdiv", V(r, "Output VD"), mna([0, 1, 2], res, vsrc=[(1, 0, p["V"])])[2])
    un = mna([0, 1, 2], [(1, 2, R1), (2, 0, R2)], vsrc=[(1, 0, p["V"])])[2]; ld = mna([0, 1, 2], [(1, 2, R1), (2, 0, R2), (2, 0, RL)], vsrc=[(1, 0, p["V"])])[2]
    chk("vdiv err", V(r, "Error if load ignored"), (un - ld) / ld * 100, 1e-5)
    for row in rows(r, 0):
        x = row["x"] * 1e3
        chk("vdiv un", row["un"], mna([0, 1, 2], [(1, 2, R1), (2, 0, x)], vsrc=[(1, 0, p["V"])])[2], 1e-5)
        chk("vdiv ld", row["ld"], mna([0, 1, 2], [(1, 2, R1), (2, 0, x), (2, 0, RL)], vsrc=[(1, 0, p["V"])])[2], 1e-5)
    # current divider (current source into node 1, R1 and R2 to ground)
    p = rnd(specs["idiv"]); r = c.compute("idiv", p); I, R1, R2 = p["I"] * 1e-3, p["R1"] * 1e3, p["R2"] * 1e3
    s = mna([0, 1], [(1, 0, R1), (1, 0, R2)], isrc=[(0, 1, I)])
    chk("idiv I2", V(r, "I2"), s[1] / R2 * 1e3); chk("idiv I1", V(r, "I1"), s[1] / R1 * 1e3)
    # Thevenin: full circuit and independent VTH / RTH extraction
    p = rnd(specs["thev"]); r = c.compute("thev", p); Vs, R1, R2, R3, R4 = p["V"], p["R1"] * 1e3, p["R2"] * 1e3, p["R3"] * 1e3, p["R4"] * 1e3
    full = mna([0, 1, 2, 3], [(1, 2, R1), (2, 0, R2), (2, 3, R3), (3, 0, R4)], vsrc=[(1, 0, Vs)])
    chk("thev VOUT", V(r, "VOUT (Thevenin)"), full[3]); chk("thev mesh", V(r, "VOUT (mesh check)"), full[3])
    oc = mna([0, 1, 2], [(1, 2, R1), (2, 0, R2)], vsrc=[(1, 0, Vs)])[2]            # open-circuit at terminals (before R3,R4)
    tst = mna([0, 1, 2], [(1, 2, R1), (2, 0, R2)], vsrc=[(1, 0, 0.0)], isrc=[(0, 2, 1.0)])[2]  # 1 A test source, source shorted
    chk("thev VTH", V(r, "VTH"), oc); chk("thev RTH", V(r, "RTH"), tst)
    for row in rows(r, 0):
        x = row["x"] * 1e3; chk("thev sweep", row["th"], mna([0, 1, 2, 3], [(1, 2, R1), (2, 0, R2), (2, 3, R3), (3, 0, x)], vsrc=[(1, 0, Vs)])[3], 1e-5)
    # superposition: node 1 = V1 side via R1, node 3 = V2 side via R3, R2 to ground
    p = rnd(specs["super"]); r = c.compute("super", p); V1, V2, R1, R2, R3 = p["V1"], p["V2"], p["R1"] * 1e3, p["R2"] * 1e3, p["R3"] * 1e3
    def sup(a, b): return mna([0, 1, 2, 4], [(1, 2, R1), (2, 0, R2), (4, 2, R3)], vsrc=[(1, 0, a), (4, 0, b)])[2]
    chk("sup total", V(r, "Total VO"), sup(V1, V2)); chk("sup V1", V(r, "From V1"), sup(V1, 0)); chk("sup V2", V(r, "From V2"), sup(0, V2)); chk("sup nodal", V(r, "Nodal check"), sup(V1, V2))
    for row in rows(r, 0): chk("sup sweep", row["t"], sup(V1, row["x"]), 1e-5)
print("circuits 1-7 independent checks:", n, "failures:", len(bad)); [print(" ", b) for b in bad[:15]]

# ---- switch: reference model re-derived independently + design numbers
bad2 = 0
for t in range(300):
    p = rnd(specs["switch"]); r = c.compute("switch", p)
    RC, RB, beta, il, isk, vin = p["RC"] * 1e3, p["RB"] * 1e3, p["beta"], p["IL"] * 1e-3, p["ISINK"] * 1e-3, p["VIN"]
    ib = max(0, (vin - .6) / RB); need = (12 - .2) / RC + isk
    reg = "OFF" if ib == 0 else ("SATURATED" if beta * ib >= need else "ACTIVE")
    vo = 12 - RC * il if reg == "OFF" else (0.2 if reg == "SATURATED" else max(0.2, 12 - RC * (beta * ib + il)))
    ok = V(r, "Region") == reg and abs(V(r, "Output VOUT") - vo) < 1e-9 and abs(V(r, "Base current IB") - ib * 1e3) < 1e-9
    rcd = (12 - 10) / il if il > 1e-6 else (12 - 10) / 1e-6
    rbd = (12 - .6) / ((12 / rcd + isk) / beta); ok &= abs(V(r, "Design RB for this beta") - rbd / 1e3) < 1e-6 * max(1, rbd / 1e3)
    bad2 += not ok
d = c.compute("switch", {})
print("switch random checks failures:", bad2, "| defaults:", V(d, "Region"), V(d, "Output VOUT"), "V, RB design", round(V(d, "Design RB for this beta"), 2), "k (report 35.6)")
off = c.compute("switch", dict(VIN=0)); print("  OFF output:", V(off, "Output VOUT"), "V (spec >10)  | ON output:", V(d, "Output VOUT"), "V (spec <0.4)")
print("  forced beta at VIN=12:", round((11.8 / 2e3 + 10e-3) / ((12 - .6) / 35.6e3), 2), "(<50 means saturates)")

# ---- amplifier: design verified by solving the REAL biased circuit, then small-signal gain
dd = c.amp_design(12, .01, 8, 4, 100, 4)
print("\nAMP design:", {k: round(v, 4) for k, v in dd.items() if k in ("RC", "RE", "RE1", "RE2", "VTH", "RTH", "R1", "R2")})
for lab, R1, R2 in (("exact (R1=9.6k, R2=6.857k)", dd["R1"], dd["R2"]), ("report as printed (8k / 11.2k)", 8e3, 11.2e3), ("report swapped (11.2k / 8k)", 11.2e3, 8e3)):
    vth = 12 * R2 / (R1 + R2); rth = R1 * R2 / (R1 + R2); ib = (vth - .6) / (rth + 101 * 400); ic = 100 * ib
    print(f"  {lab}: VB-bias IC={ic*1e3:.3f} mA, VC={12-ic*400:.3f} V, VE={(ic+ib)*400:.3f} V")
re = .026 / .01; print("  gain = RC/(RE1+re) =", round(400 / (100 + re), 4))
ra = c.compute("amp", {}); print("  app default gain:", round(V(ra, "Real gain"), 4), "| swing p-p:", round(V(ra, "Output swing"), 3), "| warnings:", ra["warnings"])
# time series & bode vs independent formulas
ch = ra["charts"]
for row in ch[1]["rows"]:
    t = row["x"] * 1e-3; vin = .5 * math.sin(2 * math.pi * 1000 * t); vc = 12 - (.01 + vin / (100 + re)) * 400
    chk("amp vc", row["vc"], min(12, max(4.2, vc)), 1e-5)
for row in ch[2]["rows"]:
    w = 2 * math.pi * row["x"]; z = 300 / (1 + 1j * w * 300 * 1000e-6); g = 20 * math.log10(400 / abs(100 + re + z)); chk("amp bode", row["g"], g, 1e-5)
print("  amp series checks failures so far:", len(bad))
print("  Bode: low-freq gain", round(ch[2]["rows"][0]["g"], 2), "dB (RC/(RE+re)=", round(20*math.log10(400/(400+re)), 2), ") high-freq", round(ch[2]["rows"][-1]["g"], 2), "dB vs 20log(3.899)=", round(20*math.log10(400/(100+re)), 2))

# ---- markers sit on their curves, no NaN/inf anywhere, extremes + random
def walk(o):
    if isinstance(o, float) and (math.isnan(o) or math.isinf(o)): yield o
    elif isinstance(o, dict):
        for v in o.values(): yield from walk(v)
    elif isinstance(o, list):
        for v in o: yield from walk(v)
mk = nanc = 0
for sp in c.specs():
    combos = [{i["key"]: i["min"] for i in sp["inputs"] if i["type"] == "number"}, {i["key"]: i["max"] for i in sp["inputs"] if i["type"] == "number"}]
    for t in range(150): combos.append(rnd(sp))
    for p in combos:
        r = c.compute(sp["id"], p); nanc += len(list(walk(r)))
        for chrt in r["charts"]:
            m = chrt["marker"]
            if m and chrt["kind"] == "line":
                xs = [q["x"] for q in chrt["rows"]]; ys = [q[m["key"]] for q in chrt["rows"]]
                if xs[0] <= m["x"] <= xs[-1]:
                    yi = float(np.interp(m["x"], xs, ys)) if chrt["xScale"] == "linear" else float(np.interp(math.log(m["x"]), [math.log(a) for a in xs], ys))
                    mk += 1
                    if abs(yi - m["y"]) > 0.02 * max(1, abs(m["y"])) + 0.02 * (max(ys) - min(ys)): bad.append(f"marker off curve {sp['id']} {chrt['title']} {m} vs {yi}")
                else: bad.append(f"marker outside x-range {sp['id']} {chrt['title']} x={m['x']}")
print(f"\nmarker-on-curve checks: {mk}; NaN/inf values found: {nanc}")
print("TOTAL failures:", len(bad)); [print(" ", b) for b in bad[:15]]
