from unittest import TestCase
from unittest.mock import Mock
from core.generator import Grid,generate
from core.diagnostics import diagnose
from simulation.simulator import Simulator,Config
from gui.map_view import draw


class NetworkDiagnosis(TestCase):
    def test_default(self):
        sim=Simulator(generate(Grid(20,20,5),15,24,42))
        report=diagnose(sim)
        self.assertEqual(report.ceiling,100)
        self.assertEqual(report.critical,dict(S1=89.59,S4=87.46,S5=89.11,S9=86.43,S13=87.4))
        c=Mock()
        c.winfo_width.return_value=c.winfo_height.return_value=600
        draw(c,sim.network,True,True,sim,report.critical)
        self.assertEqual(sum(call.kwargs.get("tags")=="critical" for call in c.create_oval.call_args_list),5)

    def test_redundant(self):
        sim=Simulator(generate(Grid(20,20,5),15,42,42))
        self.assertIsNone(diagnose(sim).ceiling)

    def test_infeasible(self):
        sim=Simulator(generate(Grid(20,20,5),15,24,42),Config(threshold=95))
        self.assertEqual(diagnose(sim).ceiling,0)

    def test_fractional(self):
        sim=Simulator(generate(Grid(1,1,1),1,3,7),Config(1,.3,0,100))
        self.assertEqual(diagnose(sim).ceiling,3)
