from dataclasses import dataclass
from decimal import Decimal
from math import isfinite
from core.coverage import footprint, covered_points, N

ACTIVE, SLEEP, DEAD = "ACTIVE", "SLEEP", "DEAD"


@dataclass(frozen=True)
class Config:
    energy: float = 100
    active_cost: float = 1
    sleep_cost: float = 0.1
    threshold: float = 90

    def __post_init__(self):
        if not all(type(x) in (float,int) and isfinite(x) for x in vars(self).values()):
            raise ValueError("Wpisz skończone liczby.")
        if not 0 < self.threshold <= 100:
            raise ValueError("Wymagane pokrycie musi być większe od 0 i nie większe niż 100%.")
        if not 0 <= self.sleep_cost <= self.active_cost <= self.energy or self.active_cost <= 0:
            raise ValueError("Koszt pracy musi być dodatni, do poziomu baterii. Koszt snu od 0 do kosztu pracy.")


@dataclass(frozen=True)
class Round:
    number: int
    coverage: float
    active_count: int
    remaining: float


class Simulator:
    def __init__(self, network, config=Config()):
        self.network = network
        self.config = config
        self.total = len(network.pois) or N*N
        self.masks = {s.id: footprint(network.grid, s, network.pois) for s in network.sensors}
        self.cost = Decimal(str(config.active_cost))
        self.sleep = Decimal(str(config.sleep_cost))
        self.initial = {s.id:Decimal(str(s.initial(config))) for s in network.sensors}
        self.energy = self.initial.copy()
        self.active = {k for k,e in self.energy.items() if e >= self.cost}
        self.history = []
        self.reason = ""
        self.refresh()

    def state(self, name):
        if self.energy[name] < self.cost:
            return DEAD
        return ACTIVE if name in self.active else SLEEP

    def refresh(self):
        self.coverage = covered_points(self.masks, self.active) * 100 / self.total
        self.remaining = float(sum(self.energy.values()))
        if self.coverage < self.config.threshold:
            alive = [k for k in self.energy if self.state(k) != DEAD]
            if covered_points(self.masks, alive)*100/self.total < self.config.threshold:
                self.reason = "Nawet wszystkie sprawne czujniki nie osiągają progu pokrycia."

    def select(self, names):
        chosen = set(names)
        if self.reason or not chosen <= self.energy.keys() or any(self.state(i)==DEAD for i in chosen):
            raise ValueError("Nie można zastosować tego wyboru czujników.")
        self.active = chosen
        self.refresh()

    def step(self):
        if self.reason:
            return False
        if self.coverage < self.config.threshold:
            self.reason = "Pokrycie wybranych czujników jest poniżej progu."
            return False
        previous, count = self.coverage, len(self.active)
        for key, value in self.energy.items():
            if value < self.cost:
                continue
            self.energy[key] = max(Decimal(0), value - (self.cost if key in self.active else self.sleep))
            if self.energy[key] < self.cost:
                self.active.discard(key)
        self.refresh()
        self.history.append(Round(len(self.history)+1, previous, count, self.remaining))
        return True
