from math import isfinite
from random import Random
from .network import Grid, Network, Sensor


def generate(grid: Grid, count: int, radius: float, seed: int | None = None) -> Network:
    """Losowanie bez zwracania. Węzły na brzegu też są dostępne."""
    limit = min(grid.nodes, 2000)
    if type(count) is not int or not 0 <= count <= limit:
        raise ValueError(f"Dla tej siatki podaj od 0 do {limit} czujników.")
    if not isfinite(radius) or not 0 < radius <= 100000:
        raise ValueError("Promień musi być dodatni i nie większy niż 100 000 m.")
    indices = Random(seed).sample(range(grid.nodes), count)
    sensors = tuple(Sensor(f"S{i}", *grid.coordinates(node), radius)
                    for i, node in enumerate(indices, start=1))
    return Network(grid, sensors)
