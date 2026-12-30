import unittest
from core.generator import Grid, generate
from core.network import Network, Sensor
from simulation.simulator import Simulator, Config, DEAD, SLEEP
from optimization.objective import evaluate


class SimulationTests(unittest.TestCase):
    def setUp(self):
        self.net = generate(Grid(20,20,5),15,24,42)
        self.pair = generate(Grid(1,1,1),2,3,7)

    def test_equal(self):
        s = Simulator(self.net,Config(threshold=93.17))
        self.assertEqual(s.coverage,93.17)
        self.assertTrue(s.step())

    def test_rejected(self):
        s = Simulator(self.net,Config(threshold=95))
        self.assertFalse(s.step())
        self.assertEqual((s.remaining,len(s.history)),(1500,0))

    def test_lifetime(self):
        s = Simulator(self.net)
        for _ in range(100):
            self.assertTrue(s.step())
        self.assertFalse(s.step())
        self.assertEqual(s.history[-1].coverage,93.17)
        self.assertEqual(s.remaining,0)
        self.assertEqual(s.coverage,0)

    def test_sleep(self):
        s = Simulator(self.pair,Config(2,1,0.1,100))
        s.select({"S1"})
        self.assertEqual(s.state("S2"),SLEEP)
        s.step()
        self.assertEqual(str(s.energy["S2"]),"1.9")
        s.step()
        self.assertEqual(s.state("S1"),DEAD)
        self.assertFalse(s.reason)
        s.select({"S2"})
        self.assertTrue(s.step())
        self.assertTrue(s.reason)
        self.assertEqual(s.history[-1].number,3)

    def test_overlap(self):
        s = Simulator(self.pair)
        self.assertEqual(s.coverage,100)
        s.select({"S1"})
        self.assertEqual(s.coverage,100)

    def test_schedule(self):
        self.assertEqual(evaluate(self.pair,Config(2,1,0,100),
                                  [{"S1"}]*2+[{"S2"}]*2),4)

    def test_fail_choice(self):
        s = Simulator(self.pair)
        s.select(set())
        self.assertFalse(s.step())
        self.assertTrue(s.reason)
        self.assertEqual(len(s.history),0)

    def test_empty(self):
        self.assertFalse(Simulator(Network(Grid(2,2,1),())).step())

    def test_invalid(self):
        for t in (0,-1,101,float("nan")):
            with self.assertRaises(ValueError):
                Config(threshold=t)

    def test_fractional_cost(self):
        s=Simulator(self.pair,Config(0.3,0.1,0,100))
        self.assertEqual([s.step() for _ in range(4)],[True,True,True,False])
