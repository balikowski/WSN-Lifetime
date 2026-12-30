import csv
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import Mock

from core.diagnostics import diagnose
from core.generator import Grid, generate
from core.network import Network, Sensor
from experiments.runner import run
from experiments.single_export import save_run
from gui.map_view import draw
from optimization.objective import evaluate
from optimization.registry import METHODS, Options, optimize
from simulation.scenario import load_scenario, parse, serialize
from simulation.simulator import Config, Simulator

EXAMPLE = Path(__file__).resolve().parents[1] / "examples" / "punkty.txt"


class ScenarioTests(TestCase):
    def setUp(self):
        self.net,self.cfg = load_scenario(EXAMPLE)

    def test_round_trip(self):
        s = replace(self.net.sensors[0],energy=4.5)
        net = replace(self.net,sensors=(s,*self.net.sensors[1:]))
        self.assertEqual(parse(serialize(net,self.cfg)),(net,self.cfg))

    def test_area_round_trip(self):
        net = generate(Grid(20,20,5),15,24,42)
        loaded,cfg = parse(serialize(net,Config()))
        self.assertEqual(loaded,net)
        self.assertEqual(Simulator(loaded,cfg).coverage,93.17)

    def test_invalid_file(self):
        data = EXAMPLE.read_text(encoding="utf-8")
        for old,new in (("P3 =","P2 ="),("S2 =","S1 ="),("P3 = 80","P3 = -1"),
                        ("energia = 10","energia = nan"),("prog = 100","prog = 101"),
                        ("krok = 5","krok = 0"),("15 30 18","15 30 -1"),
                        ("15 30 18","15 30 18 -1"),("P1 = 20 25","P1 = 20"),
                        ("[czujniki]","[problem]"),("S1 =","1S =")):
            with self.subTest(field=old), self.assertRaises(ValueError):
                parse(data.replace(old,new))

    def test_manual_coverage(self):
        sim = Simulator(self.net,self.cfg)
        sim.select({"S1","S2","S6"})
        self.assertAlmostEqual(sim.coverage,200/3)
        self.assertFalse(sim.step())
        self.assertEqual(sim.remaining,60)

    def test_known_optimum(self):
        # Każdy punkt ma dwóch obserwatorów po 10 rund, sen jest bezpłatny.
        for method in METHODS:
            with self.subTest(method=method):
                p,plan = optimize(method,self.net,self.cfg)
                result = evaluate(self.net,self.cfg,map(p.decode,plan))
                self.assertEqual(result,len(plan))
                self.assertEqual(result,10 if method=="All Active" else 20)

    def test_sensor_radius_boundary(self):
        sensor = Sensor("A",3,4,5)
        net = Network(Grid(10,10,1),(sensor,),((0,0),))
        cfg = Config(3,1,0,100)
        sim = Simulator(net,cfg)
        self.assertEqual(sim.coverage,100)
        self.assertEqual(diagnose(sim).critical,{"A":0})
        smaller = replace(net,sensors=(replace(sensor,radius=4.99),))
        self.assertTrue(Simulator(smaller,cfg).reason)

    def test_individual_batteries(self):
        net = Network(Grid(10,10,1),(Sensor("A",1,1,5,2),Sensor("B",2,1,5,3),
                                     Sensor("C",4,1,5,0)),((5,1),))
        cfg = Config(10,1,0,100)
        for method in METHODS:
            with self.subTest(method=method):
                p,plan = optimize(method,net,cfg)
                self.assertTrue(all(p.decode(row) <= {"A","B"} for row in plan))
                self.assertEqual(evaluate(net,cfg,map(p.decode,plan)),len(plan))
                self.assertIn(len(plan),range(3,6))
        one = replace(net,sensors=net.sensors[:1])
        self.assertEqual(diagnose(Simulator(one,cfg)).ceiling,2)

    def test_random_series_preserves_targets(self):
        net = replace(self.net,sensors=(replace(self.net.sensors[0],radius=1,energy=3),
                                       *self.net.sensors[1:]))
        rows = list(run(net,self.cfg,{"All Active":Options()},1,20,seed=50,instances=2))
        for row in rows:
            self.assertEqual(row.parameters["poi"]," ".join(map(str,net.pois)))
            self.assertTrue(row.parameters["batteries"].startswith("S1=3 "))
            self.assertTrue(row.parameters["radii"].startswith("S1=1 "))

    def test_csv_batteries(self):
        sim = Simulator(self.net,self.cfg)
        selections = ["S1 S3 S5","S2 S3 S6"]
        for ids in selections:
            sim.select(ids.split())
            sim.step()
        with TemporaryDirectory() as tmp:
            path = Path(tmp)/"wynik.csv"
            save_run(path,sim,"Ręcznie",{},None,None,None,selections)
            with path.open(encoding="utf-8-sig") as file:
                a,b = list(csv.DictReader(file,delimiter=";"))
        self.assertEqual(a["liczba_aktywnych"],"3")
        self.assertEqual(b["aktywne_id"],selections[1])
        self.assertEqual(a["S1_bateria"],"9,0")
        self.assertEqual(b["S3_bateria"],"8,0")
        self.assertEqual(b["S4_bateria"],"10,0")
        self.assertEqual(b["energia_pozostała"],"54,0")

    def test_map(self):
        canvas = Mock()
        canvas.winfo_width.return_value = canvas.winfo_height.return_value = 420
        sim = Simulator(self.net,self.cfg)
        sim.select({"S1","S3"})
        draw(canvas,self.net,True,True,sim)
        self.assertEqual(len([c for c in canvas.create_oval.call_args_list if c.kwargs.get("tags")=="disk"]),2)
        self.assertEqual(canvas.create_polygon.call_count,3)
        self.assertEqual(len({c.kwargs["fill"] for c in canvas.create_polygon.call_args_list}),2)
