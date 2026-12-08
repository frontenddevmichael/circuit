"""The coupled sliders: after any drag, the circuit's laws must still hold and nothing may go out of range."""
import sys, random, unittest
sys.path.insert(0, "python")
import circuits as c


def close(a, b, tol=2e-3):
    return abs(a - b) <= tol * max(1, abs(b))


class Coupling(unittest.TestCase):
    def test_laws_hold_after_random_drags(self):
        random.seed(7)
        for sp in c.specs():
            nums = [i for i in sp["inputs"] if i["type"] == "number"]
            p = c.step(sp["id"], {i["key"]: i["default"] for i in sp["inputs"]})["params"]
            for _ in range(300):
                i = random.choice(nums)
                p[i["key"]] = random.uniform(i["min"], i["max"])
                r = c.step(sp["id"], p, i["key"])
                p, q = r["params"], r["params"]
                for k, (lo, hi) in r["limits"].items():
                    self.assertTrue(lo - 1e-6 <= q[k] <= hi + 1e-6, (sp["id"], k, q[k], lo, hi))
                t = sp["id"]
                if t == "ohm": self.assertTrue(close(q["I"], q["V"] / q["R"]))
                if t == "kvl": self.assertTrue(close(q["VR1"] + q["VR2"], q["V"]) and close(q["VR1"] * q["R2"], q["VR2"] * q["R1"]))
                if t == "kcl": self.assertTrue(close(q["I2"] + q["I3"] + q["I4"], q["Iin"]) and min(q["I2"], q["I3"], q["I4"]) >= -1e-6)
                if t == "idiv": self.assertTrue(close(q["I1"] + q["I2"], q["I"]) and close(q["I1"] * q["R1"], q["I2"] * q["R2"]))
                if t == "thev": self.assertTrue(close(q["VTH"], q["V"] * q["R2"] / (q["R1"] + q["R2"])) and close(q["RTH"], c.par(q["R1"], q["R2"])))
                if t == "switch": self.assertTrue(close(q["IB"], max(0, (q["VIN"] - 0.6) / q["RB"])))
                if t == "amp": self.assertTrue(all("CLIPPING" in w for w in r["result"]["warnings"]))

    def test_examples(self):
        r = c.step("ohm", dict(V=12, R=1, I=24), "I")["params"]; self.assertAlmostEqual(r["R"], 0.5)      # I up -> R comes down
        r = c.step("kcl", dict(Iin=10, I2=3, I3=2, I4=5), "I2")  # unchanged values stay put
        self.assertAlmostEqual(r["params"]["I4"], 5)
        r = c.step("kcl", dict(Iin=10, I2=9, I3=2, I4=5), "I2")["params"]; self.assertAlmostEqual(r["I3"], 1)  # I3 gives way
        r = c.step("switch", dict(auto=True, IL=1, ISINK=10, beta=50), "auto")["params"]; self.assertAlmostEqual(r["RB"], 35.6, 1)


if __name__ == "__main__":
    unittest.main()
