"""Model niezależny od Tkintera. Wszystkie odległości są w metrach."""
from dataclasses import dataclass
from math import isfinite


@dataclass(frozen=True)
class Grid:
    columns: int
    rows: int
    step: float

    def __post_init__(self):
        if not all(type(v) is int and 1 <= v <= 200 for v in (self.columns, self.rows)):
            raise ValueError("Liczba kolumn i wierszy musi wynosić od 1 do 200.")
        if not isfinite(self.step) or not 0.01 <= self.step <= 10000:
            raise ValueError("Bok pola musi wynosić od 0,01 do 10 000 m.")

    @property
    def width(self):
        return self.columns * self.step

    @property
    def height(self):
        return self.rows * self.step

    @property
    def nodes(self):
        return (self.columns + 1) * (self.rows + 1)

    def coordinates(self, index: int):
        if not 0 <= index < self.nodes:
            raise IndexError(index)
        row, col = divmod(index, self.columns + 1)
        return col * self.step, row * self.step


@dataclass(frozen=True)
class Sensor:
    id: str
    x: float
    y: float
    radius: float


@dataclass(frozen=True)
class Network:
    grid: Grid
    sensors: tuple[Sensor, ...]
