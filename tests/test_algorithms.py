import unittest
from threading import Event
from unittest.mock import Mock
from gui.window import App
from core.generator import generate, Grid
from simulation.simulator import Simulator, Config
from optimization.registry import METHODS, Options, optimize
from optimization.objective import evaluate


class Algorithms(unittest.TestCase):
    def setUp(self):
        self.network = generate(Grid(8,8,2),10,8,42)
        self.opts = Options(population=5, generations=4, iterations=10, samples=8)

    def test_replay_and_repeatability(self):
        for name in METHODS:
            for threshold in (35,75,90,100):
                with self.subTest(name=name,threshold=threshold):
                    cfg = Config(3,0.5,0.1,threshold)
                    p,plan = optimize(name,self.network,cfg,self.opts)
                    self.assertEqual(plan,optimize(name,self.network,cfg,self.opts)[1])
                    self.assertEqual(len(plan),evaluate(self.network,cfg,map(p.decode,plan)))
                    sim = Simulator(self.network,cfg)
                    for row in plan:
                        sim.select(p.decode(row))
                        self.assertTrue(sim.step())
                    self.assertTrue(sim.reason)

    def test_no_solution(self):
        net = generate(Grid(2,2,1),0,1)
        for name in METHODS:
            self.assertEqual(optimize(name,net,Config(),self.opts)[1],[])

    def test_single_round_gui(self):
        for name in METHODS:
            view = Mock()
            view.options = Options(limit=1)
            view.sim = Simulator(self.network,Config(threshold=30))
            view.problem,view.plan = optimize(name,self.network,view.sim.config,view.options)
            App.tick(view,False)
            self.assertEqual(len(view.sim.history),1)
            self.assertIn("limit",view.sim.reason)

    def test_cancellation(self):
        stop = Event()
        stop.set()
        for name in METHODS:
            with self.assertRaises(InterruptedError):
                optimize(name,self.network,Config(threshold=30),self.opts,stop)

    def test_energy_balancing(self):
        net = generate(Grid(1,1,1),2,3,7)
        cfg = Config(2,1,0,100)
        p,plan = optimize("Energy-Aware Greedy",net,cfg)
        self.assertEqual(len(plan),4)
        self.assertNotEqual(plan[0],plan[1])
        self.assertEqual(len(optimize("All Active",net,cfg)[1]),2)
