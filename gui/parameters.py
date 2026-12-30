"""Jedna lista pól steruje widocznością i odczytem parametrów."""
from optimization.base import Options

STOCHASTIC = ("limit", "seed", "samples")
FIELDS = {
    "Ręcznie": (),
    "All Active": ("limit",),
    "Greedy Coverage": ("limit",),
    "Energy-Aware Greedy": ("limit",),
    "Random Search": STOCHASTIC,
    "Simulated Annealing": STOCHASTIC + ("iterations", "temperature", "cooling"),
    "Genetic Algorithm": STOCHASTIC + ("population", "generations", "mutation"),
}
LABELS = {
    "limit": "Limit rund", "seed": "Ziarno algorytmu",
    "samples": "Próby budowy puli", "iterations": "Liczba iteracji",
    "temperature": "Temp. początkowa", "cooling": "Chłodzenie",
    "population": "Wielkość populacji", "generations": "Liczba pokoleń",
    "mutation": "Prawdop. mutacji",
}


def label(method, key):
    if method == "Random Search" and key == "samples":
        return "Próby na rundę"
    return LABELS[key]


def read_options(method, fields, *, repair=False):
    values = {}
    for key in FIELDS[method]:
        convert = float if key in ("temperature", "cooling", "mutation") else int
        try:
            values[key] = convert(fields[key].get().strip().replace(",", "."))
            Options(**{key: values[key]})
        except ValueError:
            if not repair:
                raise ValueError(f"Sprawdź pole „{label(method, key)}”.") from None
            values[key] = getattr(Options(), key)
            fields[key].set(str(values[key]))
    return Options(**values)
