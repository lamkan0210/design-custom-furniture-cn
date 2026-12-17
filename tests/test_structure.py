"""Independent reference cases for static screening. Units in mm, N and MPa."""
import json
import math
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from check_structure import evaluate, section


def run(**changes):
    case = dict(model="simple", name="reference", basis="analytical unit test",
                span_mm=1000, section=dict(shape="rectangle", width_mm=12, depth_mm=10),
                E_MPa=200000, density_kg_m3=None, uniform_total_N=0, points_N_mm=[[48,500]])
    case.update(changes)
    return evaluate({"cases":[case]})["results"][0]


def check_case(**params):
    return evaluate({"cases":[dict(name="reference",basis="test",**params)]})["results"][0]


class Structure(unittest.TestCase):
    def test_midspan_simple(self):
        r = run()
        self.assertAlmostEqual(r["peak_deflection_mm"],5)
        self.assertAlmostEqual(r["deflection_at_mm"],500)
        self.assertAlmostEqual(r["max_abs_moment_Nm"],12)
        self.assertAlmostEqual(r["max_abs_bending_MPa"],60)
        self.assertAlmostEqual(r["reactions"]["left_N"],24)

    def test_full_uniform_load(self):
        r = run(points_N_mm=[], uniform_total_N=100)
        self.assertAlmostEqual(r["max_abs_moment_Nm"],12.5)
        self.assertAlmostEqual(r["peak_deflection_mm"],5*100*1000**3/(384*2e8))

    def test_quarter_span(self):
        r = run(points_N_mm=[[100,250]])
        self.assertAlmostEqual(r["reactions"]["right_N"],25)
        self.assertAlmostEqual(r["moment_at_mm"],250)
        self.assertAlmostEqual(r["max_abs_moment_Nm"],18.75)
        d = math.sqrt((1000**2-250**2)/3)
        self.assertAlmostEqual(r["deflection_at_mm"],1000-d)
        self.assertAlmostEqual(r["peak_deflection_mm"],100*250*d**3/(3*2e8*1000))

    def test_superposition(self):
        r = run(uniform_total_N=100,points_N_mm=[[24,250],[24,750]])
        self.assertAlmostEqual(r["deflection_at_mm"],500)
        self.assertAlmostEqual(r["max_abs_moment_Nm"],18.5)
        self.assertAlmostEqual(r["peak_deflection_mm"],
                               2*24*250*(3*1000**2-4*250**2)/(48*2e8)+5*100*1000**3/(384*2e8))

    def test_cantilever(self):
        r = run(model="cantilever",points_N_mm=[[12,1000]],uniform_total_N=8)
        self.assertAlmostEqual(r["max_abs_moment_Nm"],16)
        self.assertAlmostEqual(r["reactions"]["root_N"],20)
        self.assertAlmostEqual(r["peak_deflection_mm"],25)

    def test_self_weight(self):
        r = run(points_N_mm=[],density_kg_m3=7850)
        self.assertAlmostEqual(r["total_transverse_N"],.00012*7850*9.80665)

    def test_sharp_rhs_and_rotation(self):
        a = dict(shape="rhs",width_mm=20,depth_mm=30,wall_mm=2)
        b = dict(shape="rhs",width_mm=30,depth_mm=20,wall_mm=2)
        self.assertAlmostEqual(section(a)[1],21565.3333333333)
        self.assertAlmostEqual(run(section=b)["peak_deflection_mm"]/run(section=a)["peak_deflection_mm"],
                               21565.3333333333/11125.3333333333)

    def test_table_properties(self):
        self.assertEqual(run(section=dict(shape="properties",area_mm2=120,I_mm4=1000,Z_mm3=200)),run())

    def test_tube(self):
        r = section(dict(shape="tube",diameter_mm=25,wall_mm=3))
        self.assertAlmostEqual(r[1],math.pi*(25**4-19**4)/64)

    def test_limit_has_basis(self):
        self.assertEqual(run()["checks"],[])
        with self.assertRaises(ValueError):
            run(stress_limit_MPa=40)
        r = run(stress_limit_MPa=40,limit_source="unit test")
        self.assertAlmostEqual(r["checks"][0]["margin"], -20)
        self.assertEqual(r["checks"][0]["outcome"],"exceeds")

    def test_angle(self):
        r = check_case(model="rotation",height_mm=690,angle_deg=.1)
        self.assertAlmostEqual(r["offset_mm"],1.2042784,places=5)

    def test_edge_moment(self):
        p = dict(model="edge",vertical_N_mm=[[400,200],[90,-250]],outward_N_mm=[[40,700]])
        self.assertAlmostEqual(check_case(**p)["net_restoring_Nm"], 29.5)
        p["outward_N_mm"] = [[100,700]]
        self.assertAlmostEqual(check_case(**p)["net_restoring_Nm"], -12.5)

    def test_invalid_load_or_section(self):
        for kwargs in ({"points_N_mm":[[10,1200]]},{"E_MPa":0},{"E_MPa":True},
                       {"uniform_total_N":-1},{"model":"fixed_fixed"},{"extra_load":100},
                       {"section":dict(shape="tube",diameter_mm=20,wall_mm=10)},
                       {"points_N_mm":[[10,float("nan")]]}):
            with self.assertRaises(ValueError):
                run(**kwargs)

    def test_cli(self):
        p = subprocess.run([sys.executable,str(ROOT/"scripts/check_structure.py"),
                            str(ROOT/"examples/structure.json")],text=True,capture_output=True)
        self.assertEqual(p.returncode,0,p.stderr)
        self.assertEqual(len(json.loads(p.stdout)["results"]),3)
        p = subprocess.run([sys.executable,str(ROOT/"scripts/check_structure.py")],
                           input='{"cases":[], "cases":[]}',text=True,capture_output=True)
        self.assertEqual(p.returncode,2)

if __name__ == "__main__":
    unittest.main()
