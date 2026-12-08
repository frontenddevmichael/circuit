import sys, json, unittest
sys.path.insert(0, "python")
import circuits as c
def v(r, label): return next(x["value"] for x in r["values"] if x["label"] == label)
class T(unittest.TestCase):
    def test_ohm(self): self.assertAlmostEqual(v(c.compute("ohm", {}), "Current I"), 12.0)
    def test_kvl(self):
        r = c.compute("kvl", {}); self.assertAlmostEqual(v(r, "VR1"), 4); self.assertAlmostEqual(v(r, "VR2"), 8)
    def test_kcl(self): self.assertAlmostEqual(v(c.compute("kcl", {}), "I4"), 5)
    def test_vdiv(self):
        self.assertAlmostEqual(v(c.compute("vdiv", {}), "Output VD"), 5)
        r = c.compute("vdiv", dict(loaded=True, RL=10)); self.assertAlmostEqual(v(r, "Output VD"), 4.7619, 3)
        self.assertAlmostEqual(v(r, "Error if load ignored"), 5.0, 1)
    def test_idiv(self): self.assertAlmostEqual(v(c.compute("idiv", {}), "I2"), 2.5)
    def test_thev(self):
        r = c.compute("thev", {}); self.assertAlmostEqual(v(r, "VTH"), 8); self.assertAlmostEqual(v(r, "RTH"), 666.6667, 3)
        self.assertAlmostEqual(v(r, "VOUT (Thevenin)"), 4.5); self.assertAlmostEqual(v(r, "VOUT (mesh check)"), 4.5)
        for row in r["charts"][0]["rows"]: self.assertAlmostEqual(row["th"], row["me"], 4)
    def test_super(self):
        r = c.compute("super", {}); self.assertAlmostEqual(v(r, "From V1"), 2.0); self.assertAlmostEqual(v(r, "From V2"), 1.2)
        self.assertAlmostEqual(v(r, "Total VO"), 3.2); self.assertAlmostEqual(v(r, "Nodal check"), 3.2)
        self.assertAlmostEqual(v(c.compute("super", dict(V1=5, V2=-5, R1=1, R3=1)), "Total VO"), 0)
    def test_switch(self):
        r = c.compute("switch", {}); self.assertEqual(v(r, "Region"), "SATURATED"); self.assertAlmostEqual(v(r, "Design RB for this beta"), 35.6, 1)
        self.assertEqual(v(c.compute("switch", dict(VIN=0)), "Region"), "OFF")
        self.assertAlmostEqual(v(c.compute("switch", dict(VIN=0)), "Output VOUT"), 10.0)
        self.assertEqual(v(c.compute("switch", dict(RB=100)), "Region"), "ACTIVE")
    def test_amp(self):
        d = c.amp_design(12, .01, 8, 4, 100, 4)
        self.assertAlmostEqual(d["RC"], 400); self.assertAlmostEqual(d["RE1"], 100); self.assertAlmostEqual(d["RE2"], 300)
        self.assertAlmostEqual(d["VTH"], 5); self.assertAlmostEqual(d["RTH"], 4000); self.assertAlmostEqual(d["R1"], 9600); self.assertAlmostEqual(d["R2"], 6857.14, 1)
        r = c.compute("amp", {}); self.assertAlmostEqual(v(r, "Real gain"), 3.9, 1); self.assertEqual(r["warnings"], [])
        self.assertTrue(any("CLIPPING" in w for w in c.compute("amp", dict(VIN=3))["warnings"]))
    def test_all_json_and_extremes(self):
        s = json.loads(c.specs_json()); self.assertEqual(len(s), 9)
        for sp in s:
            for ext in ("min", "max"):
                p = {i["key"]: i[ext] for i in sp["inputs"] if i["type"] == "number"}
                json.loads(c.compute_json(sp["id"], json.dumps(p)))
            json.loads(c.compute_json(sp["id"], "{}"))
if __name__ == "__main__": unittest.main()
