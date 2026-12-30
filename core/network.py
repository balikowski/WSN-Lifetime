"""Model niezależny od Tkintera. Wszystkie odległości są w metrach."""
from dataclasses import dataclass
from math import isfinite
import re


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
    energy: float | None = None

    def __post_init__(self):
        if not isinstance(self.id,str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,31}",self.id):
            raise ValueError("ID czujnika musi zaczynać się literą, np. S1.")
        if not 0 < self.radius <= 100000:
            raise ValueError("Promień musi być dodatni i nie większy niż 100 000 m.")
        if self.energy is not None and (not isfinite(self.energy) or self.energy < 0):
            raise ValueError("Energia czujnika nie może być ujemna.")

    def initial(self, config):
        return config.energy if self.energy is None else self.energy


@dataclass(frozen=True)
class Network:
    grid: Grid
    sensors: tuple[Sensor, ...]
    pois: tuple[tuple[float, float], ...] = ()

    def __post_init__(self):
        if len(self.sensors) > 2000 or len(self.pois) > 10000:
            raise ValueError("Dopuszczalne jest do 2000 czujników i 10 000 POI.")
        if len({s.id for s in self.sensors}) != len(self.sensors):
            raise ValueError("Identyfikatory czujników muszą być unikalne.")
        if len(set(self.pois)) != len(self.pois):
            raise ValueError("Punkty POI nie mogą się powtarzać.")
        points = [(s.x,s.y) for s in self.sensors]
        if len(set(points)) != len(points):
            raise ValueError("Każdy czujnik powinien mieć osobne położenie.")
        for x,y in (*self.pois, *points):
            if not (0 <= x <= self.grid.width and 0 <= y <= self.grid.height):
                raise ValueError(f"Punkt ({x}, {y}) leży poza obszarem sieci.")
