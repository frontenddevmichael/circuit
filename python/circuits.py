"""SLAA067 circuit models (Ron Mancini, TI). Pure Python, standard library only,
functions only. Runs unchanged in the browser (Pyodide) and in plain CPython.
Units at the interface: volts, kilo-ohms (kΩ), milliamps (mA), microfarads (µF)."""
import json
import math


# ---------- small helpers ----------
def clamp(x, lo, hi):
    return max(lo, min(hi, x))


def par(a, b):
    return a * b / (a + b)


def lin(a, b, n=60):
    return [a + (b - a) * i / (n - 1) for i in range(n)]


def geo(a, b, n=60):
    return [a * (b / a) ** (i / (n - 1)) for i in range(n)]


def si(x, unit):
    ax = abs(x)
    if ax == 0:
        return "0 " + unit
    for p, s in ((1e3, "k"), (1, ""), (1e-3, "m"), (1e-6, "µ")):
        if ax >= p:
            return f"{x / p:.4g} {s}{unit}"
    return f"{x:.3g} {unit}"


def num(key, label, unit, lo, hi, step, default, linked=False):
    return dict(type="number", key=key, label=label, unit=unit, min=lo, max=hi, step=step, default=default, linked=linked)


def toggle(key, label, default=False):
    return dict(type="toggle", key=key, label=label, default=default)


def val(label, value, unit=""):
    return dict(label=label, value=value, unit=unit)


def rows_of(xs, **series):
    return [dict(x=round(x, 6), **{k: round(v[i], 6) for k, v in series.items()}) for i, x in enumerate(xs)]


def chart(title, xl, yl, keys, rows, kind="line", marker=None, xscale="linear", stacked=False):
    return dict(title=title, xLabel=xl, yLabel=yl, keys=[dict(key=k[0], label=k[1], dash=k[2], color=(k[3] if len(k) > 3 else None)) for k in keys],
                rows=rows, kind=kind, marker=marker, xScale=xscale, stacked=stacked)


def out(values, steps, charts, warnings=None):
    return dict(values=values, steps=steps, charts=charts, warnings=warnings or [])


def getp(p, spec):
    """Read parameters with defaults, clamped to the slider limits."""
    return {i["key"]: (bool(p.get(i["key"], i["default"])) if i["type"] == "toggle"
                       else clamp(float(p.get(i["key"], i["default"])), i["min"], i["max"]))
            for i in spec["inputs"]}


# ---------- 1 Ohm's law ----------
def spec_ohm():
    return dict(
        id="ohm", title="Ohm's law", short="V = I × R",
        idea="For the same pressure, a narrower pipe lets less water through. Ohm's law puts numbers on that.",
        words="Current = voltage ÷ resistance. A bigger resistor means less current for the same voltage.",
        links="V = I × R. Move any one slider and the others follow, so the law stays true.",
        inputs=[num("V", "Source voltage V", "V", 0, 24, 0.5, 12), num("R", "Resistance R", "kΩ", 0.5, 10, 0.1, 1), num("I", "Current I", "mA", 0, 48, 0.1, 12, True)],
        symbols=[["V", "voltage: the electrical push, in volts"], ["I", "current: the flow of charge, in amps"],
                 ["R", "resistance: how hard it is to push current through, in ohms"], ["P", "power: energy used each second, in watts"]],
        say=["Think of a pump pushing water through a pipe: V is the pressure, I is the flow, R is how narrow the pipe is.",
             "Watch the dot on the graph: when I drag V up, the current climbs along a straight line.",
             "Now I raise R. The line gets flatter: the same push now gives less current.",
             "That one rule, V = I × R, is the base of every circuit that follows."])


def calc_ohm(p):
    q = getp(p, spec_ohm())
    V, R = q["V"], q["R"] * 1e3
    I = V / R
    xs = lin(0, 24, 49)
    rows = rows_of(xs, a=[x / (R / 2) * 1e3 for x in xs], b=[x / R * 1e3 for x in xs], c=[x / (2 * R) * 1e3 for x in xs])
    return out([val("Current I", I * 1e3, "mA"), val("Power P", V * I * 1e3, "mW")],
               [f"I = V ÷ R = {si(V, 'V')} ÷ {si(R, 'Ω')} = {si(I, 'A')}",
                f"P = V × I = {si(V, 'V')} × {si(I, 'A')} = {si(V * I, 'W')}"],
               [chart("Current against voltage", "Voltage (V)", "Current (mA)",
                      [("a", f"R/2 = {si(R / 2, 'Ω')}", False), ("b", f"R = {si(R, 'Ω')}", False), ("c", f"2R = {si(2 * R, 'Ω')}", False)],
                      rows, marker=dict(x=V, y=I * 1e3, key="b"))])


# ---------- 2 KVL ----------
def spec_kvl():
    return dict(
        id="kvl", title="Kirchhoff's voltage law", short="Drops add up to the source",
        idea="The battery gives the charge a fixed amount of push per trip around the loop. It must spend all of it before it gets back.",
        words="Battery voltage = the sum of all the voltage drops around the loop.",
        inputs=[num("V", "Source voltage V", "V", 1, 24, 0.5, 12), num("R1", "Resistor R1", "kΩ", 0.1, 10, 0.1, 1),
                num("R2", "Resistor R2", "kΩ", 0.1, 10, 0.1, 2),
                num("VR1", "Drop on R1", "V", 0, 24, 0.1, 4, True), num("VR2", "Drop on R2", "V", 0, 24, 0.1, 8, True)],
        links="The two drops always add up to V. Drag a drop and the other drop, and a resistor, move with it.",
        symbols=[["V", "battery voltage"], ["R1, R2", "the two resistors in series"], ["VR1, VR2", "the voltage used up by each resistor"],
                 ["I", "the single current that flows around the loop"]],
        say=["There is one loop, so the same current flows through both resistors.",
             "The bigger resistor uses up the bigger share of the voltage.",
             "On the left, the two drops stacked are exactly as tall as the battery. Whatever I change, that stays true.",
             "That is Kirchhoff's voltage law: nothing is left over at the end of the loop."])


def calc_kvl(p):
    q = getp(p, spec_kvl())
    V, R1, R2 = q["V"], q["R1"] * 1e3, q["R2"] * 1e3
    I = V / (R1 + R2)
    v1, v2 = I * R1, I * R2
    xs = lin(0, 24, 25)
    bar = [dict(x="Battery", V=V, VR1=0, VR2=0), dict(x="Drops", V=0, VR1=v1, VR2=v2)]
    return out([val("Current I", I * 1e3, "mA"), val("VR1", v1, "V"), val("VR2", v2, "V"), val("VR1 + VR2", v1 + v2, "V")],
               [f"I = V ÷ (R1 + R2) = {si(V, 'V')} ÷ {si(R1 + R2, 'Ω')} = {si(I, 'A')}",
                f"VR1 = I × R1 = {si(v1, 'V')}   VR2 = I × R2 = {si(v2, 'V')}",
                f"Check: {v1:.4g} V + {v2:.4g} V = {v1 + v2:.4g} V = battery"],
               [chart("Battery against drops", "", "Volts", [("V", "Battery", False, 3), ("VR1", "Drop on R1", False, 0), ("VR2", "Drop on R2", False, 1)],
                      bar, kind="bar", stacked=True),
                chart("Drops as the battery changes", "Battery voltage (V)", "Volts", [("VR1", "VR1", False), ("VR2", "VR2", False)],
                      rows_of(xs, VR1=[x * R1 / (R1 + R2) for x in xs], VR2=[x * R2 / (R1 + R2) for x in xs]),
                      marker=dict(x=V, y=v1, key="VR1"))])


# ---------- 3 KCL ----------
def spec_kcl():
    return dict(
        id="kcl", title="Kirchhoff's current law", short="Current in = current out",
        idea="Water cannot vanish or pile up at a pipe junction. Whatever flows in must flow out.",
        words="Current in = current out, added up across all branches.",
        inputs=[num("Iin", "Current in", "mA", 1, 20, 0.5, 10), num("I2", "Branch I2", "mA", 0, 20, 0.5, 3),
                num("I3", "Branch I3", "mA", 0, 20, 0.5, 2), num("I4", "Branch I4", "mA", 0, 20, 0.5, 5, True)],
        links="Iin = I2 + I3 + I4. Push one branch up and the others give way.",
        symbols=[["Iin", "current arriving at the junction"], ["I2, I3", "currents you choose for two branches"],
                 ["I4", "the third branch: whatever is left"]],
        say=["Picture a pipe splitting into three. All the water that arrives has to leave.",
             "I choose the current in and two of the branches. The third is forced: I4 = Iin − I2 − I3.",
             "The two bars are always the same height. That is the law.",
             "Push I2 up and I3 gives way. The junction never creates current, so nothing can go negative."])


def calc_kcl(p):
    q = getp(p, spec_kcl())
    Iin, I2, I3 = q["Iin"], q["I2"], q["I3"]
    I4 = Iin - I2 - I3
    w = [] if I4 >= 0 else ["I2 + I3 is larger than the current in, so I4 is negative: that branch would carry current INTO the junction."]
    bars = [dict(x="Into junction", Iin=Iin, I2=0, I3=0, I4=0),
            dict(x="Out of junction", Iin=0, I2=I2, I3=I3, I4=max(I4, 0))]
    return out([val("I4", I4, "mA"), val("Total out", I2 + I3 + I4, "mA")],
               [f"I4 = Iin − I2 − I3 = {Iin:.4g} − {I2:.4g} − {I3:.4g} = {I4:.4g} mA",
                f"Check: {I2:.4g} + {I3:.4g} + {I4:.4g} = {I2 + I3 + I4:.4g} mA = Iin"],
               [chart("Into and out of the junction", "", "Current (mA)",
                      [("Iin", "Current in", False), ("I2", "I2", False), ("I3", "I3", False), ("I4", "I4", False)], bars, kind="bar", stacked=True)], w)


# ---------- 4 Voltage divider ----------
def spec_vdiv():
    return dict(
        id="vdiv", title="Voltage divider", short="VD = V × R2 ÷ (R1 + R2)",
        idea="Two pipes in series share one pressure drop, and the narrower pipe uses up more of it.",
        words="Output = input voltage × (R2 ÷ the total resistance).",
        inputs=[num("V", "Input voltage V", "V", 1, 24, 0.5, 10), num("R1", "Resistor R1", "kΩ", 0.1, 20, 0.1, 1),
                num("R2", "Resistor R2", "kΩ", 0.1, 20, 0.1, 1), num("VD", "Output VD", "V", 0, 24, 0.1, 5, True), toggle("loaded", "Connect a load RL"),
                num("RL", "Load RL", "kΩ", 0.1, 100, 0.1, 10)],
        links="VD follows V, R1 and R2. Drag VD and R2 moves to deliver it.",
        symbols=[["V", "input voltage"], ["R1", "top resistor"], ["R2", "bottom resistor; the output is taken across it"],
                 ["RL", "a load connected to the output"], ["VD", "output voltage"], ["R2‖RL", "R2 and RL in parallel"]],
        say=["Same current through both resistors, so the bigger resistor takes the bigger share of the voltage.",
             "With R1 equal to R2 the output is exactly half. Now I change R2 and the dot slides along the curve.",
             "Here is the catch. I connect a load. It gives the current an extra path, so the output drops.",
             "At ten times R2 the error is about five percent. At the same size as R2, it is huge."])


def calc_vdiv(p):
    q = getp(p, spec_vdiv())
    V, R1, R2, RL, on = q["V"], q["R1"] * 1e3, q["R2"] * 1e3, q["RL"] * 1e3, q["loaded"]
    un = V * R2 / (R1 + R2)
    r2e = par(R2, RL) if on else R2
    vd = V * r2e / (R1 + r2e)
    vl = V * par(R2, RL) / (R1 + par(R2, RL))
    err = (un - vl) / vl * 100
    xs = lin(0.1e3, 20e3, 60)
    st = [f"I = V ÷ (R1 + R2) = {si(V, 'V')} ÷ {si(R1 + R2, 'Ω')} = {si(V / (R1 + R2), 'A')}",
          f"Unloaded: VD = V × R2 ÷ (R1 + R2) = {un:.4g} V"]
    if on:
        st += [f"Loaded: R2‖RL = {si(r2e, 'Ω')}", f"VD = V × (R2‖RL) ÷ (R1 + R2‖RL) = {vd:.4g} V",
               f"Ignoring the load is {err:.3g}% too high"]
    ratio = geo(0.5, 100, 50)
    e = [((V * R2 / (R1 + R2)) - V * par(R2, r * R2) / (R1 + par(R2, r * R2))) / (V * par(R2, r * R2) / (R1 + par(R2, r * R2))) * 100
         for r in ratio]
    return out([val("Output VD", vd, "V"), val("Unloaded VD", un, "V"), val("Error if load ignored", err, "%")], st,
               [chart("Output against R2", "R2 (kΩ)", "Output (V)", [("un", "Unloaded", False), ("ld", f"Loaded, RL = {si(RL, 'Ω')}", True)],
                      rows_of([x / 1e3 for x in xs], un=[V * x / (R1 + x) for x in xs],
                              ld=[V * par(x, RL) / (R1 + par(x, RL)) for x in xs]),
                      marker=dict(x=R2 / 1e3, y=vd, key="ld" if on else "un")),
                chart("Error from ignoring the load", "RL ÷ R2", "Error (%)", [("e", "Error", False)], rows_of(ratio, e=e),
                      marker=dict(x=RL / R2, y=err, key="e") if 0.5 <= RL / R2 <= 100 else None, xscale="log")])


# ---------- 5 Current divider ----------
def spec_idiv():
    return dict(
        id="idiv", title="Current divider", short="I2 = I × R1 ÷ (R1 + R2)",
        idea="Water reaching a fork takes both branches, but more flows down the wider, easier one.",
        words="Branch current = total current × (the other resistor ÷ the total resistance).",
        inputs=[num("I", "Total current I", "mA", 1, 20, 0.5, 10), num("R1", "Resistor R1", "kΩ", 0.1, 20, 0.1, 1),
                num("R2", "Resistor R2", "kΩ", 0.1, 20, 0.1, 3),
                num("I1", "Branch I1", "mA", 0, 20, 0.1, 7.5, True), num("I2", "Branch I2", "mA", 0, 20, 0.1, 2.5, True)],
        links="I1 + I2 = I, and I1 × R1 = I2 × R2. Drag a branch and the other branch and a resistor move.",
        symbols=[["I", "total current entering the parallel pair"], ["R1, R2", "the two parallel resistors"],
                 ["I1, I2", "the current in each branch"], ["V", "voltage across both branches (the same for each)"]],
        say=["Parallel branches share one pressure, so the easier path gets more current.",
             "Notice it is backwards from the voltage divider: the other resistor goes on top.",
             "As I raise R2, it takes less current and R1 takes more. The two always add up to the total.",
             "Check: both branches have the same voltage, I1 × R1 equals I2 × R2."])


def calc_idiv(p):
    q = getp(p, spec_idiv())
    I, R1, R2 = q["I"] * 1e-3, q["R1"] * 1e3, q["R2"] * 1e3
    I2 = I * R1 / (R1 + R2)
    I1 = I - I2
    xs = lin(0.1e3, 20e3, 60)
    return out([val("I1", I1 * 1e3, "mA"), val("I2", I2 * 1e3, "mA"), val("Voltage V", I1 * R1, "V")],
               [f"I2 = I × R1 ÷ (R1 + R2) = {si(I, 'A')} × {si(R1, 'Ω')} ÷ {si(R1 + R2, 'Ω')} = {si(I2, 'A')}",
                f"I1 = I − I2 = {si(I1, 'A')}",
                f"Check: I1 × R1 = {I1 * R1:.4g} V and I2 × R2 = {I2 * R2:.4g} V"],
               [chart("Branch currents against R2", "R2 (kΩ)", "Current (mA)", [("I1", "I1 (in R1)", False), ("I2", "I2 (in R2)", False)],
                      rows_of([x / 1e3 for x in xs], I1=[(I - I * R1 / (R1 + x)) * 1e3 for x in xs], I2=[I * R1 / (R1 + x) * 1e3 for x in xs]),
                      marker=dict(x=R2 / 1e3, y=I2 * 1e3, key="I2"))])


# ---------- 6 Thevenin ----------
def thevenin_vout(V, R1, R2, R3, R4):
    vth = V * R2 / (R1 + R2)
    rth = par(R1, R2)
    return vth, rth, vth * R4 / (rth + R3 + R4)


def mesh_vout(V, R1, R2, R3, R4):
    det = (R1 + R2) * (R2 + R3 + R4) - R2 * R2
    i1 = V * (R2 + R3 + R4) / det
    i2 = V * R2 / det
    return i2 * R4, i1, i2


def spec_thev():
    return dict(
        id="thev", title="Thevenin's theorem", short="One battery + one resistor",
        idea="Any messy circuit, seen from two terminals, acts like one battery with one resistor in series.",
        words="Replace the messy part by VTH (open-circuit voltage) in series with RTH (resistance seen looking in).",
        inputs=[num("V", "Source V", "V", 1, 24, 0.5, 12), num("R1", "R1", "kΩ", 0.1, 10, 0.1, 1), num("R2", "R2", "kΩ", 0.1, 10, 0.1, 2),
                num("VTH", "Thevenin VTH", "V", 0, 24, 0.1, 8, True), num("RTH", "Thevenin RTH", "kΩ", 0.05, 5, 0.01, 0.667, True),
                num("R3", "R3", "kΩ", 0.1, 10, 0.1, 0.5), num("R4", "Load R4", "kΩ", 0.1, 10, 0.1, 1.5)],
        links="VTH and RTH come from V, R1 and R2. Drag either one and the divider resistors re-form to match.",
        symbols=[["V", "source voltage"], ["R1, R2", "the divider pair"], ["R3", "series resistor"], ["R4", "the load we care about"],
                 ["VTH", "Thevenin voltage: open-circuit voltage"], ["RTH", "Thevenin resistance: R1‖R2 with the source shorted"]],
        say=["Step one: remove the load and find the voltage at the terminals with the divider rule. That is VTH.",
             "Step two: short the source and find the resistance looking in. That is RTH, R1 in parallel with R2.",
             "Step three: put the load back and use the divider rule again.",
             "The dashed line is the long two-loop method. It lies exactly on the Thevenin line, with far more algebra."])


def calc_thev(p):
    q = getp(p, spec_thev())
    V, R1, R2, R3, R4 = q["V"], q["R1"] * 1e3, q["R2"] * 1e3, q["R3"] * 1e3, q["R4"] * 1e3
    vth, rth, vo = thevenin_vout(V, R1, R2, R3, R4)
    vm, i1, i2 = mesh_vout(V, R1, R2, R3, R4)
    xs = lin(0.1e3, 10e3, 60)
    return out([val("VTH", vth, "V"), val("RTH", rth, "Ω"), val("VOUT (Thevenin)", vo, "V"), val("VOUT (mesh check)", vm, "V")],
               [f"VTH = V × R2 ÷ (R1 + R2) = {vth:.4g} V",
                f"RTH = R1‖R2 = {si(rth, 'Ω')}",
                f"VOUT = VTH × R4 ÷ (RTH + R3 + R4) = {vo:.4g} V",
                f"Mesh check: I2 = {si(i2, 'A')}, VOUT = I2 × R4 = {vm:.4g} V"],
               [chart("Output against load R4", "R4 (kΩ)", "VOUT (V)", [("th", "Thevenin", False), ("me", "Two-loop mesh", True)],
                      rows_of([x / 1e3 for x in xs], th=[thevenin_vout(V, R1, R2, R3, x)[2] for x in xs],
                              me=[mesh_vout(V, R1, R2, R3, x)[0] for x in xs]), marker=dict(x=R4 / 1e3, y=vo, key="th")),
                chart("Load current against R4", "R4 (kΩ)", "I2 (mA)", [("i", "I2", False)],
                      rows_of([x / 1e3 for x in xs], i=[mesh_vout(V, R1, R2, R3, x)[2] * 1e3 for x in xs]),
                      marker=dict(x=R4 / 1e3, y=i2 * 1e3, key="i"))])


# ---------- 7 Superposition ----------
def superpos(V1, V2, R1, R2, R3):
    a = V1 * par(R2, R3) / (R1 + par(R2, R3))
    b = V2 * par(R1, R2) / (R3 + par(R1, R2))
    return a, b, a + b


def nodal(V1, V2, R1, R2, R3):
    return (V1 / R1 + V2 / R3) / (1 / R1 + 1 / R2 + 1 / R3)


def spec_super():
    return dict(
        id="super", title="Superposition", short="Add the effect of each source",
        idea="If two people push a swing, the motion is the sum of what each push would do alone.",
        words="Total output = effect of source 1 alone + effect of source 2 alone.",
        inputs=[num("V1", "Source V1", "V", -12, 12, 0.5, 5), num("V2", "Source V2", "V", -12, 12, 0.5, 3),
                num("R1", "R1", "kΩ", 0.1, 10, 0.1, 1), num("R2", "R2", "kΩ", 0.1, 10, 0.1, 2), num("R3", "R3", "kΩ", 0.1, 10, 0.1, 1),
                num("VO", "Output VO", "V", -12, 12, 0.1, 3.2, True)],
        links="VO is the sum of what each source does alone. Drag VO and V2 moves to deliver it.",
        symbols=[["V1, V2", "the two independent sources"], ["R1, R2, R3", "the three resistors"],
                 ["From V1", "output with V2 grounded"], ["From V2", "output with V1 grounded"], ["‖", "in parallel"]],
        say=["Two sources, one output. I take one source at a time and ground the other.",
             "Each time it is just a voltage divider, so each answer comes out in a clean form.",
             "Then I add the two. The thick line is the sum, and an independent nodal calculation lands on the same number.",
             "Try V1 = +5 and V2 = −5 with R1 equal to R3: the output is zero, because the pushes cancel."])


def calc_super(p):
    q = getp(p, spec_super())
    V1, V2, R1, R2, R3 = q["V1"], q["V2"], q["R1"] * 1e3, q["R2"] * 1e3, q["R3"] * 1e3
    a, b, t = superpos(V1, V2, R1, R2, R3)
    n = nodal(V1, V2, R1, R2, R3)
    xs = lin(-12, 12, 49)
    st = [f"V2 grounded: output from V1 = V1 × (R2‖R3) ÷ (R1 + R2‖R3) = {a:.4g} V",
          f"V1 grounded: output from V2 = V2 × (R1‖R2) ÷ (R3 + R1‖R2) = {b:.4g} V",
          f"Total = {a:.4g} + {b:.4g} = {t:.4g} V", f"Independent nodal check = {n:.4g} V"]
    w = ["The two sources cancel exactly: output = 0 V."] if abs(t) < 1e-6 else []
    return out([val("From V1", a, "V"), val("From V2", b, "V"), val("Total VO", t, "V"), val("Nodal check", n, "V")], st,
               [chart("Output against V2", "V2 (V)", "Output (V)", [("a", "From V1 alone", True), ("b", "From V2 alone", True), ("t", "Total", False)],
                      rows_of(xs, a=[superpos(V1, x, R1, R2, R3)[0] for x in xs], b=[superpos(V1, x, R1, R2, R3)[1] for x in xs],
                              t=[superpos(V1, x, R1, R2, R3)[2] for x in xs]), marker=dict(x=V2, y=t, key="t"))], w)


# ---------- 8 Saturated switch ----------
V_SW, VBE, VCES = 12.0, 0.6, 0.2


def switch_point(vin, RC, RB, beta, il, isink):
    ib = max(0.0, (vin - VBE) / RB)
    ic_req = (V_SW - VCES) / RC + isink
    if ib == 0:
        return ib, "off", V_SW - RC * il
    if beta * ib >= ic_req:
        return ib, "saturated", VCES
    return ib, "active", max(VCES, V_SW - RC * (beta * ib + il))


def spec_switch():
    return dict(
        id="switch", title="Transistor as a switch", short="Fully off or fully on",
        idea="A transistor is a valve controlled by a tiny current. As a switch it is either shut or wide open.",
        words="Base resistor = (input voltage − 0.6 V) ÷ the base current needed, and base current needed = collector current ÷ beta.",
        links="IB = (VIN − 0.6) ÷ RB. Drag IB and VIN follows. Switch on the design rule and RC and RB size themselves.",
        inputs=[toggle("auto", "Follow the design rule"), num("VIN", "Input voltage VIN", "V", 0, 12, 0.1, 12), num("RC", "Collector resistor RC", "kΩ", 0.5, 10, 0.1, 2),
                num("RB", "Base resistor RB", "kΩ", 5, 100, 0.1, 35.6), num("IB", "Base current IB", "mA", 0, 2.5, 0.01, 0.32, True), num("beta", "Gain beta", "", 10, 200, 1, 50),
                num("IL", "Load drawn when off", "mA", 0, 5, 0.1, 1), num("ISINK", "Load sunk when on", "mA", 0, 20, 0.5, 10)],
        symbols=[["VIN", "input voltage at the base resistor"], ["RC", "collector (pull-up) resistor"], ["RB", "base resistor"],
                 ["beta", "current gain: IC = beta × IB"], ["IB, IC", "base and collector current"], ["VBE", "0.6 V drop at the base"]],
        say=["Off: no base current, so no collector current, and RC pulls the output up near the supply.",
             "On: enough base current to open the valve fully, and the output sits at about 0.2 volts.",
             "RC is sized for the off case: a 2 volt drop at 1 milliamp means 2 kilohms.",
             "RB is sized for the on case: sixteen milliamps divided by beta, 50, is 0.32 milliamps, which gives 35.6 kilohms.",
             "Lower RB or lower beta and watch the switch fail to saturate.",
             "Now switch on the design rule: RC and RB size themselves from the specification, and the switch saturates again."])


def calc_switch(p):
    q = getp(p, spec_switch())
    vin, RC, RB, beta, il, isink = q["VIN"], q["RC"] * 1e3, q["RB"] * 1e3, q["beta"], q["IL"] * 1e-3, q["ISINK"] * 1e-3
    ib, reg, vo = switch_point(vin, RC, RB, beta, il, isink)
    ic_req = (V_SW - VCES) / RC + isink
    fb = ic_req / ib if ib > 0 else float("inf")
    rc_d = (V_SW - 10) / max(il, 1e-6)
    ic_d = V_SW / rc_d + isink
    rb_d = (V_SW - VBE) / (ic_d / beta)
    st = [f"Design: RC = (12 − 10) ÷ {si(il, 'A')} = {si(rc_d, 'Ω')}", f"IC = 12 ÷ RC + {si(isink, 'A')} = {si(ic_d, 'A')}",
          f"IB = IC ÷ beta = {si(ic_d / beta, 'A')}", f"RB = (12 − 0.6) ÷ IB = {si(rb_d, 'Ω')}",
          f"Now: IB = (VIN − 0.6) ÷ RB = {si(ib, 'A')}; collector current needed to hold the output low = {si(ic_req, 'A')}"]
    if ib > 0:
        st.append(f"Forced beta = {fb:.3g} against available beta {beta:.0f}")
    w = []
    if reg == "active":
        w.append("The transistor is only partly on (active region): the output is neither clearly high nor clearly low.")
    if reg == "saturated" and vo >= 0.4:
        w.append("Output is not below 0.4 V.")
    xs = lin(0, 12, 121)
    pts = [switch_point(x, RC, RB, beta, il, isink) for x in xs]
    return out([val("Region", {"off": "OFF", "active": "ACTIVE", "saturated": "SATURATED"}[reg]), val("Output VOUT", vo, "V"),
                val("Base current IB", ib * 1e3, "mA"), val("Design RB for this beta", rb_d / 1e3, "kΩ")], st,
               [chart("Output against input", "VIN (V)", "VOUT (V)", [("vo", "VOUT", False), ("hi", "Spec: above 10 V when off", True), ("lo", "Spec: below 0.4 V when on", True)],
                      rows_of(xs, vo=[x[2] for x in pts], hi=[10] * len(xs), lo=[0.4] * len(xs)), marker=dict(x=vin, y=vo, key="vo")),
                chart("Base current against input", "VIN (V)", "IB (mA)", [("ib", "IB", False)], rows_of(xs, ib=[x[0] * 1e3 for x in pts]),
                      marker=dict(x=vin, y=ib * 1e3, key="ib"))], w)


# ---------- 9 Amplifier ----------
def amp_design(VCC, IC, VC, VE, beta, G):
    RC, RE, IB = (VCC - VC) / IC, VE / IC, IC / beta
    VTH = VE + VBE + 0.4
    RTH = 0.4 / IB
    k = VTH / VCC
    RE1 = RC / G
    return dict(RC=RC, RE=RE, IB=IB, VB=VE + VBE, VTH=VTH, RTH=RTH, k=k,
                R1=RTH / k if k > 0 else float("inf"), R2=RTH / (1 - k) if k < 1 else float("inf"), RE1=RE1, RE2=RE - RE1)


def spec_amp():
    return dict(
        id="amp", title="Transistor amplifier", short="Gain ≈ RC ÷ RE1",
        idea="Keep the valve half open and wiggle it a little. A tiny wiggle at the input becomes a bigger wiggle at the output.",
        words="Gain ≈ collector resistor ÷ the unbypassed emitter resistor (RC ÷ RE1). The output is upside down.",
        links="The resting point has limits. VC cannot cross VE or VCC, and the gain cannot drop below what RE allows.",
        inputs=[num("VCC", "Supply VCC", "V", 6, 24, 0.5, 12), num("IC", "Rest current IC", "mA", 1, 30, 0.5, 10),
                num("VC", "Collector rest VC", "V", 3, 20, 0.5, 8), num("VE", "Emitter rest VE", "V", 1, 10, 0.5, 4),
                num("beta", "Gain beta", "", 20, 300, 5, 100), num("G", "Target gain", "", 1, 20, 0.5, 4),
                num("VIN", "Input swing (peak to peak)", "V", 0.1, 3, 0.1, 1), num("CE", "Bypass capacitor CE", "µF", 1, 2200, 1, 1000)],
        symbols=[["VCC", "supply voltage"], ["IC, IB", "collector and base current at rest"], ["VC, VB, VE", "collector, base and emitter voltages at rest"],
                 ["RC", "collector resistor"], ["RE1", "emitter resistor that sets the gain"], ["RE2", "rest of RE, bypassed for AC by CE"],
                 ["R1, R2", "bias divider: R1 to the supply, R2 to ground"], ["re", "the transistor's own small resistance, 26 mV ÷ IC"]],
        say=["First the quiet DC resting point: ten milliamps, collector at 8 volts, emitter at 4 volts. That leaves 2 volts of room each way.",
             "RC and RE come straight from Ohm's law. R1 and R2 set the base voltage, designed with Thevenin.",
             "Now the signal: a small input wiggle changes the collector current, and RC turns that into a bigger voltage wiggle.",
             "The output is flipped upside down: more input current means a bigger drop across RC.",
             "Push the input swing up and watch the output clip when it runs out of headroom."])


def calc_amp(p):
    q = getp(p, spec_amp())
    VCC, IC, VC, VE, beta, G, vpp, CE = q["VCC"], q["IC"] * 1e-3, q["VC"], q["VE"], q["beta"], q["G"], q["VIN"], q["CE"] * 1e-6
    w = []
    if VC >= VCC:
        VC = VCC - 0.5
        w.append("VC must be below VCC; it was moved to VCC − 0.5 V.")
    if VE + VBE + 0.4 >= VCC:
        w.append("The bias divider cannot give this base voltage from this supply.")
        return out([], [], [], w)
    d = amp_design(VCC, IC, VC, VE, beta, G)
    if d["RE2"] < 0:
        w.append("Target gain too low for this RE: RE1 = RC ÷ G would be larger than the whole emitter resistor RE, so RE2 would be negative.")
        d["RE2"] = 0.0
        d["RE1"] = d["RE"]
    re = 0.026 / IC
    gain = d["RC"] / (d["RE1"] + re)
    ts = lin(0, 3e-3, 121)
    vin = [0.5 * vpp * math.sin(2 * math.pi * 1000 * t) for t in ts]
    lo, hi = VE + VCES, VCC
    vc_raw = [VCC - (IC + v / (d["RE1"] + re)) * d["RC"] for v in vin]
    vc = [clamp(x, lo, hi) for x in vc_raw]
    if any(x != y for x, y in zip(vc_raw, vc)):
        w.append("CLIPPING: the output ran out of headroom (above VCC or into saturation).")
    fs = geo(0.01, 1e6, 100)
    gdb = []
    for f in fs:
        zE = d["RE2"] / (1 + 1j * 2 * math.pi * f * d["RE2"] * CE) if d["RE2"] > 0 else 0
        gdb.append(20 * math.log10(d["RC"] / abs(d["RE1"] + re + zE)))
    pk = min(VCC - VC, VC - lo)
    st = [f"RC = (VCC − VC) ÷ IC = {si(d['RC'], 'Ω')}   RE = VE ÷ IC = {si(d['RE'], 'Ω')}",
          f"IB = IC ÷ beta = {si(d['IB'], 'A')}   VB = VE + 0.6 = {d['VB']:.4g} V",
          f"VTH = VB + 0.4 = {d['VTH']:.4g} V   RTH = 0.4 ÷ IB = {si(d['RTH'], 'Ω')}",
          f"R1 = RTH ÷ (VTH/VCC) = {si(d['R1'], 'Ω')}   R2 = RTH ÷ (1 − VTH/VCC) = {si(d['R2'], 'Ω')}",
          f"RE1 = RC ÷ G = {si(d['RE1'], 'Ω')}   RE2 = RE − RE1 = {si(d['RE2'], 'Ω')}",
          f"Gain = RC ÷ (RE1 + re) = {d['RC']:.4g} ÷ ({d['RE1']:.4g} + {re:.2g}) = {gain:.3g}",
          "Note: the TI report prints R1 and R2 the wrong way round. Here R1 (top) is the larger resistor."]
    return out([val("RC", d["RC"], "Ω"), val("RE1 / RE2", f"{d['RE1']:.0f} / {d['RE2']:.0f}", "Ω"), val("R1 (top)", d["R1"] / 1e3, "kΩ"),
                val("R2 (bottom)", d["R2"] / 1e3, "kΩ"), val("Real gain", gain), val("Output swing", (max(vc) - min(vc)), "V p-p"),
                val("Max clean peak", pk, "V")] + ([val("CE corner frequency", 1 / (2 * math.pi * d["RE2"] * CE), "Hz")] if d["RE2"] > 0 else []), st,
               [chart("Input and output (DC removed)", "Time (ms)", "Volts", [("vi", "Input", False), ("vo", "Output (inverted)", False)],
                      rows_of([t * 1e3 for t in ts], vi=vin, vo=[x - VC for x in vc])),
                chart("Collector voltage and its limits", "Time (ms)", "Volts", [("vc", "Collector", False), ("t", "Top limit VCC", True), ("b", "Bottom limit VE + 0.2", True)],
                      rows_of([t * 1e3 for t in ts], vc=vc, t=[hi] * len(ts), b=[lo] * len(ts))),
                chart("Gain against frequency", "Frequency (Hz)", "Gain (dB)", [("g", "Gain", False)], rows_of(fs, g=gdb), xscale="log")], w)



# ---------- coupled sliders ----------
# step() is what the page calls on every slider move. It takes the new slider values and the key that was just
# moved, makes the linked sliders follow, and returns the new values, the allowed ranges and the full result.
def couple_ohm(q, ch):
    if ch == "I" and q["I"] > 1e-9:
        q["R"] = clamp(q["V"] / q["I"], 0.5, 10)
    q["I"] = clamp(q["V"] / q["R"], 0, 48)
    return {}


def couple_kvl(q, ch):
    V = q["V"]
    if ch == "VR1":
        v1 = clamp(q["VR1"], 0.05, V - 0.05)
        q["R2"] = clamp(q["R1"] * (V - v1) / v1, 0.1, 10)
    elif ch == "VR2":
        v2 = clamp(q["VR2"], 0.05, V - 0.05)
        q["R1"] = clamp(q["R2"] * (V - v2) / v2, 0.1, 10)
    q["VR1"] = V * q["R1"] / (q["R1"] + q["R2"])
    q["VR2"] = V - q["VR1"]
    return {"VR1": (0, V), "VR2": (0, V)}


def couple_kcl(q, ch):
    Iin = q["Iin"]
    if ch == "I4":
        i4 = clamp(q["I4"], 0, Iin)
        q["I3"] = Iin - q["I2"] - i4
        if q["I3"] < 0:
            q["I2"], q["I3"] = Iin - i4, 0.0
    else:
        over = q["I2"] + q["I3"] - Iin
        for k in (["I2", "I3"] if ch == "I3" else ["I3", "I2"]):
            take = min(q[k], max(over, 0))
            q[k] -= take
            over -= take
    q["I4"] = Iin - q["I2"] - q["I3"]
    return {"I2": (0, Iin), "I3": (0, Iin), "I4": (0, Iin)}


def couple_vdiv(q, ch):
    V, R1, RL, on = q["V"], q["R1"], q["RL"], q["loaded"]
    e = (lambda x: par(x, RL)) if on else (lambda x: x)
    lo, hi = V * e(0.1) / (R1 + e(0.1)), V * e(20) / (R1 + e(20))
    if ch == "VD":
        vd = clamp(q["VD"], lo, hi)
        rx = R1 * vd / (V - vd)
        q["R2"] = clamp(rx * RL / (RL - rx) if on else rx, 0.1, 20)
    q["VD"] = clamp(V * e(q["R2"]) / (R1 + e(q["R2"])), 0, V)
    return {"VD": (lo, hi)}


def couple_idiv(q, ch):
    I = q["I"]
    if ch == "I2":
        i2 = clamp(q["I2"], 0.01, I - 0.01)
        q["R2"] = clamp(q["R1"] * (I - i2) / i2, 0.1, 20)
    elif ch == "I1":
        i1 = clamp(q["I1"], 0.01, I - 0.01)
        q["R1"] = clamp(q["R2"] * (I - i1) / i1, 0.1, 20)
    q["I2"] = I * q["R1"] / (q["R1"] + q["R2"])
    q["I1"] = I - q["I2"]
    return {"I1": (0, I), "I2": (0, I)}


def couple_thev(q, ch):
    V = q["V"]
    if ch in ("VTH", "RTH"):
        vth, rth = clamp(q["VTH"], 0.01, V - 0.01), max(q["RTH"], 0.01)
        q["R1"] = clamp(rth * V / vth, 0.1, 10)
        q["R2"] = clamp(q["R1"] * vth / (V - vth), 0.1, 10)
    q["VTH"] = V * q["R2"] / (q["R1"] + q["R2"])
    q["RTH"] = par(q["R1"], q["R2"])
    return {"VTH": (0, V)}


def couple_super(q, ch):
    V1, R1, R2, R3 = q["V1"], q["R1"], q["R2"], q["R3"]
    if ch == "VO":
        k2 = par(R1, R2) / (R3 + par(R1, R2))
        q["V2"] = clamp((q["VO"] - superpos(V1, 0, R1, R2, R3)[0]) / k2, -12, 12)
    q["VO"] = superpos(V1, q["V2"], R1, R2, R3)[2]
    return {}


def couple_switch(q, ch):
    if ch in ("RB", "RC"):
        q["auto"] = False
    if q["auto"] and ch in ("IL", "ISINK", "beta", "auto"):
        q["RC"] = clamp(round(2 / max(q["IL"], 0.01), 2), 0.5, 10)
        ic = (V_SW / q["RC"]) + q["ISINK"]
        q["RB"] = clamp(round((V_SW - VBE) / (ic / q["beta"]), 1), 5, 100)
    if ch == "IB":
        q["VIN"] = clamp(VBE + q["IB"] * q["RB"], 0, 12)
    q["IB"] = max(0.0, (q["VIN"] - VBE) / q["RB"])
    return {"IB": (0, min(2.5, (12 - VBE) / q["RB"]))}


def couple_amp(q, ch):
    VCC = q["VCC"]
    ve_hi = min(10.0, VCC - 1.5)
    q["VE"] = clamp(q["VE"], 1, ve_hi)
    vc_lo, vc_hi = q["VE"] + 0.7, VCC - 0.5
    q["VC"] = clamp(q["VC"], vc_lo, vc_hi)
    g_lo = min(20.0, max(1.0, math.ceil((VCC - q["VC"]) / q["VE"] * 100 + 1e-6) / 100))
    q["G"] = clamp(q["G"], g_lo, 20)
    return {"VE": (1, ve_hi), "VC": (vc_lo, vc_hi), "G": (g_lo, 20)}


COUPLE = dict(ohm=couple_ohm, kvl=couple_kvl, kcl=couple_kcl, vdiv=couple_vdiv, idiv=couple_idiv, thev=couple_thev,
              super=couple_super, switch=couple_switch, amp=couple_amp)


def step(cid, p, changed=None):
    spec = next(s for s in specs() if s["id"] == cid)
    q = getp(p, spec)
    limits = COUPLE[cid](q, changed)
    for i in spec["inputs"]:
        if i["type"] == "number":
            lo, hi = limits.get(i["key"], (i["min"], i["max"]))
            q[i["key"]] = clamp(round(q[i["key"]], 4), lo, hi)
    return dict(params=q, limits={k: list(v) for k, v in limits.items()}, result=compute(cid, q))


# ---------- registry ----------
def specs():
    return [spec_ohm(), spec_kvl(), spec_kcl(), spec_vdiv(), spec_idiv(), spec_thev(), spec_super(), spec_switch(), spec_amp()]


def compute(cid, p):
    fn = dict(ohm=calc_ohm, kvl=calc_kvl, kcl=calc_kcl, vdiv=calc_vdiv, idiv=calc_idiv, thev=calc_thev,
              super=calc_super, switch=calc_switch, amp=calc_amp)[cid]
    return fn(p)


def specs_json():
    return json.dumps(specs())


def compute_json(cid, p_json):
    return json.dumps(compute(cid, json.loads(p_json)))


def step_json(cid, p_json, changed=None):
    return json.dumps(step(cid, json.loads(p_json), changed))
