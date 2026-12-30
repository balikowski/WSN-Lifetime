import csv
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Event
from unittest import TestCase
from core.generator import Grid, generate
from simulation.simulator import Config
from optimization.registry import METHODS, Options
from experiments.runner import run, summarize
from experiments.exporter import export


class ExperimentsTest(TestCase):
    def setUp(self):
        self.net = generate(Grid(3,3,1),4,5,7)
        self.cfg = Config(3,1,0,100)
        self.methods = {name:Options(population=4,generations=2,iterations=3) for name in METHODS}

    def test_pairing(self):
        rows = list(run(self.net,self.cfg,self.methods,2,100,seed=10,instances=2))
        self.assertEqual(len(rows),24)
        for index in (1,2):
            subset = [r for r in rows if r.instance==index]
            self.assertEqual(len({r.parameters["positions"] for r in subset}),1)
            self.assertEqual({r.algorithm_seed for r in subset},{42,43})
        summary = summarize(rows)
        self.assertEqual(len(summary),6)
        self.assertEqual(summary[0]["rounds"],3)
        self.assertEqual(summary[0]["sd"],0)
        self.assertEqual(summary[0]["used"],12)
        self.assertEqual(summary[0]["active"],4)
        self.assertEqual(summary[0]["coverage"],100)

    def test_limit(self):
        rows = list(run(self.net,self.cfg,self.methods,1,2))
        self.assertTrue(all(r.limited for r in rows))
        self.assertIsNone(summarize(rows)[0]["sd"])
        self.assertFalse(next(run(self.net,self.cfg,self.methods,1,3)).limited)

    def test_infeasible(self):
        empty = generate(self.net.grid,0,1)
        rows = list(run(empty,self.cfg,self.methods,1,4))
        self.assertTrue(all(r.rounds==0 and not r.limited and r.active is None for r in rows))

    def test_cancel(self):
        event = Event()
        series = run(self.net,self.cfg,self.methods,2,10,cancel=event)
        next(series)
        event.set()
        with self.assertRaises(InterruptedError):
            next(series)

    def test_export(self):
        rows = list(run(self.net,self.cfg,self.methods,2,5))
        with TemporaryDirectory() as folder:
            for summary,n in [(False,12),(True,6)]:
                path = Path(folder)/"test.csv"
                export(path,rows,summary)
                with path.open(encoding="utf-8-sig") as file:
                    parsed = list(csv.DictReader(file,delimiter=";"))
                self.assertEqual(len(parsed),n)
                self.assertEqual(parsed[0]["method"],"All Active")
                self.assertIn("limited",parsed[0])
