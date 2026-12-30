from unittest import TestCase
from unittest.mock import Mock, patch
from tempfile import TemporaryDirectory
from pathlib import Path
import csv
from gui.window import App
from optimization.registry import METHODS, Options, optimize
from simulation.simulator import Simulator, Config
from core.generator import Grid,generate


class SingleExport(TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name)/"wynik.csv"
        self.view = v = Mock()
        v.cancel = v.plan = v.elapsed = None
        v.network_seed = 42
        v.method = "Ręcznie"
        v.selections = []
        v.sim = Simulator(generate(Grid(2,2,1),2,5,42),Config(2,1,0,90))

    def read(self):
        with patch("gui.window.filedialog.asksaveasfilename",return_value=str(self.path)):
            App.export_run(self.view)
        with self.path.open(encoding="utf-8-sig",newline="") as stream:
            return list(csv.DictReader(stream,delimiter=";"))

    def test_partial(self):
        self.view.sim.select({"S2"})
        App.tick(self.view,False)
        row, = self.read()
        self.assertEqual(row["status"],"częściowy")
        self.assertEqual(row["aktywne_id"],"S2")
        self.assertNotIn("seed",row)

    def test_end(self):
        for _ in range(2):
            App.tick(self.view,False)
        first,last = self.read()
        self.assertEqual(last["status"],"zakończony")
        self.assertEqual(last["aktywne_id"],"S1 S2")
        self.assertEqual(float(last["zużycie_narastająco"].replace(",",".")),4)

    def test_limit(self):
        v = self.view
        for method in METHODS:
            v.method = method
            v.sim = Simulator(v.sim.network,v.sim.config)
            v.options = Options(limit=1)
            v.selections = []
            v.problem,v.plan = optimize(method,v.sim.network,v.sim.config,v.options)
            App.tick(v,False)
            row, = self.read()
            self.assertEqual(row["status"],"limit rund")
            self.assertEqual(row["metoda"],method)
            self.assertEqual("mutation" in row,method=="Genetic Algorithm")

    def test_zero(self):
        self.view.sim = Simulator(generate(Grid(2,2,1),0,1))
        row, = self.read()
        self.assertEqual(row["ukończone_rundy"],"0")
        self.assertEqual(row["runda"],"")
