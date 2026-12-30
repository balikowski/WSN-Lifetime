from tempfile import TemporaryDirectory
from pathlib import Path
from unittest import TestCase
from xml.etree import ElementTree
from gui.charts import SVG, chart, save_chart
from gui.experiments import Experiments


class Charts(TestCase):
    def test_empty(self):
        canvas = SVG()
        chart(canvas, [], 0, 90)
        self.assertIn("Uruchom",canvas.items[0])

    def test_export(self):
        rows = [dict(method="A & B", rounds=0, elapsed=0, sd=None, coverage=None,
                     active=None, used=0, limited=0)]
        with TemporaryDirectory() as folder:
            out = Path(folder)/"test.svg"
            save_chart(out,rows,90,"Test <1>")
            text = "".join(ElementTree.parse(out).getroot().itertext())
            self.assertEqual(text.count("A & B"),2)
            self.assertIn("—",text)
            self.assertIn("90%",text)

    def test_order_and_threshold(self):
        rows = [dict(method=name, rounds=n, coverage=96, active=2,used=20)
                for name,n in [("First",1),("Second",2)]]
        canvas = SVG()
        chart(canvas,rows,1,93.5)
        data = "".join(canvas.items)
        self.assertLess(data.index("Second"),data.index("First"))
        self.assertEqual(data.count("#c05c19"),2)
