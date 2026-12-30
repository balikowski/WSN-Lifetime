import tkinter as tk
import unittest
from unittest.mock import Mock, patch
from gui.parameters import FIELDS, read_options
from gui.window import App
from optimization.registry import METHODS, Options


class FormTest(unittest.TestCase):
    def setUp(self):
        self.tcl = tk.Tcl()
        self.fields = {k: tk.StringVar(self.tcl, value=str(v)) for k,v in vars(Options()).items()}

    def test_visible(self):
        self.assertEqual(set(FIELDS),set(METHODS)|{"Ręcznie"})
        with patch("gui.window.ttk") as widgets:
            app = Mock()
            app.parameter_panel.winfo_children.return_value = []
            for name in FIELDS:
                widgets.Entry.reset_mock()
                app.choice.get.return_value = name
                app.settings = {name:self.fields}
                App.show_parameters(app)
                keys = [str(c.kwargs["textvariable"]) for c in widgets.Entry.call_args_list]
                self.assertEqual(keys,[str(self.fields[k]) for k in FIELDS[name]])

    def test_invalid_sa_ignored_by_ga(self):
        self.fields["temperature"].set("abc")
        self.fields["mutation"].set("0,25")
        self.assertEqual(read_options("Genetic Algorithm",self.fields).mutation,.25)
        with self.assertRaises(ValueError):
            read_options("Simulated Annealing",self.fields)

    def test_invalid_ga_ignored_by_sa(self):
        self.fields["population"].set("-1")
        self.fields["temperature"].set("4,5")
        self.assertEqual(read_options("Simulated Annealing",self.fields).temperature,4.5)
        with self.assertRaises(ValueError):
            read_options("Genetic Algorithm",self.fields)

    def test_minimal_forms(self):
        self.assertEqual(read_options("Ręcznie",{}),Options())
        for method in ["All Active","Greedy Coverage","Energy-Aware Greedy"]:
            self.assertEqual(read_options(method,{"limit":self.fields["limit"]}),Options())
        self.assertEqual(set(FIELDS["Random Search"]),{"seed","samples","limit"})

    def test_return_to_method(self):
        self.fields["temperature"].set("abc")
        self.fields["iterations"].set("400")
        read_options("Simulated Annealing",self.fields,repair=True)
        self.assertEqual(self.fields["iterations"].get(),"400")
        self.assertEqual(self.fields["temperature"].get(),"10")
