import unittest
from unittest.mock import Mock
from core.generator import generate
from core.network import Grid
from gui.map_view import draw
from gui.window import App


class BaseTests(unittest.TestCase):
    def setUp(self):
        self.grid = Grid(4, 2, 5)

    def test_grid(self):
        self.assertEqual(self.grid.nodes, 15)
        self.assertEqual(self.grid.coordinates(14), (20, 10))

    def test_unique(self):
        net = generate(self.grid, 15, 2)
        self.assertEqual({(s.x, s.y) for s in net.sensors},
                         {(x, y) for x in range(0,21,5) for y in range(0,11,5)})

    def test_repeat(self):
        self.assertEqual(generate(self.grid, 5, 2, 42), generate(self.grid, 5, 2, 42))

    def test_no_sensors(self):
        self.assertEqual(generate(self.grid, 0, 1).sensors, ())

    def test_limits(self):
        for count, radius in [(16,2),(-1,1),(3,0),(2,float("nan"))]:
            with self.assertRaises(ValueError):
                generate(self.grid, count, radius)

    def test_grid_validation(self):
        for args in [(0,2,1),(2,2,-1),(2,201,1)]:
            with self.assertRaises(ValueError):
                Grid(*args)

    def test_drawing(self):
        canvas = Mock()
        canvas.winfo_width.return_value = 496
        canvas.winfo_height.return_value = 496
        net = generate(self.grid, 5, 2, 42)
        draw(canvas, net, True, True)
        self.assertEqual(canvas.create_line.call_count, 8)
        self.assertEqual(canvas.create_oval.call_count, 15)
        self.assertEqual(canvas.create_text.call_count, 7)
        x1,y1,x2,y2 = canvas.create_oval.call_args_list[0].args
        self.assertEqual((x2-x1,y2-y1), (80,80))
        canvas.reset_mock()
        draw(canvas, net, False, False)
        self.assertEqual(canvas.create_oval.call_count, 5)
        self.assertEqual(canvas.create_text.call_count, 2)

    def test_clipping(self):
        for width, height in [(496,496), (700,300), (300,700)]:
            canvas = Mock()
            canvas.winfo_width.return_value = width
            canvas.winfo_height.return_value = height
            draw(canvas, generate(self.grid, 15, 2), True, True)
            calls = canvas.method_calls
            tags = [c.kwargs.get("tags") for c in calls]
            self.assertLess(max(i for i,t in enumerate(tags) if t=="range"), tags.index("clip"))
            self.assertLess(tags.index("border"), tags.index("sensor"))
            x,y,r,b = calls[tags.index("border")].args
            self.assertEqual([c.args for c in calls if c.kwargs.get("tags")=="clip"],
                             [(0,0,width,y),(0,b,width,height),(0,0,x,height),(r,0,width,height)])

    def test_large_radius(self):
        canvas = Mock()
        canvas.winfo_width.return_value = canvas.winfo_height.return_value = 500
        draw(canvas, generate(self.grid, 1, 100000), True, False)
        self.assertEqual(canvas.create_oval.call_count, 1)
