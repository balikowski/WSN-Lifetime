"""Wspólny model obliczeń. Bity w masce oznaczają włączone sensory."""
from dataclasses import dataclass
from fractions import Fraction
from random import Random
from math import lcm
from core.coverage import footprint, N


@dataclass(frozen=True)
class Options:
    seed: int = 42
    limit: int = 2000
    samples: int = 24
    iterations: int = 120
    temperature: float = 10
    cooling: float = .96
    population: int = 12
    generations: int = 12
    mutation: float = .08

    def __post_init__(self):
        if not (1 <= self.limit <= 100000 and 1 <= self.samples <= 1000
                and 1 <= self.iterations <= 100000 and 0 < self.temperature <= 1e9
                and 0 < self.cooling < 1 and 4 <= self.population <= 500
                and 1 <= self.generations <= 10000 and 0 <= self.mutation <= 1):
            raise ValueError("Sprawdź zakresy parametrów algorytmu w README.")


class Problem:
    def __init__(self, network, config, options, cancel=None):
        self.opt = options
        self.rng = Random(options.seed)
        self.cancel = cancel
        self.names = [s.id for s in network.sensors]
        self.total = len(network.pois) or N*N
        self.masks = [footprint(network.grid,s,network.pois) for s in network.sensors]
        self.threshold = config.threshold
        # Dokładne całkowite jednostki energii także dla kosztów 0,1 itp.
        values = [Fraction(str(x)) for x in (config.active_cost, config.sleep_cost,
                                             *(s.initial(config) for s in network.sensors))]
        unit = lcm(*(x.denominator for x in values))
        self.cost, self.sleep, *self.initial = (int(x*unit) for x in values)

    def check(self):
        if self.cancel and self.cancel.is_set():
            raise InterruptedError

    def enough(self, union):
        return union.bit_count()*100/self.total >= self.threshold

    def alive(self, energy):
        return [i for i,e in enumerate(energy) if e >= self.cost]

    def union(self, indices):
        result = 0
        for i in indices:
            result |= self.masks[i]
        return result

    def decode(self, row):
        return frozenset(name for i,name in enumerate(self.names) if row & (1<<i))


def rounds(p, choose):
    """Metody wybierające zestaw od nowa w każdej rundzie."""
    energy = p.initial.copy()
    plan = []
    for _ in range(p.opt.limit):
        p.check()
        alive = p.alive(energy)
        if not p.enough(p.union(alive)):
            break
        chosen = sum(1<<i for i in choose(p,alive,energy))
        plan.append(chosen)
        for i,e in enumerate(energy):
            if e >= p.cost:
                energy[i] -= p.cost if chosen & (1<<i) else p.sleep
    return plan
