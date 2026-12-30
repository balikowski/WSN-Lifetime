"""Diagnostyka geometrii sieci przed pierwszą rundą."""
from dataclasses import dataclass
from fractions import Fraction


@dataclass(frozen=True)
class Diagnosis:
    maximum: float
    critical: dict[str, float]
    ceiling: int | None
    average: float

    def summary(self):
        if self.ceiling == 0:
            return f"Maksymalne pokrycie {self.maximum:.2f}% jest poniżej progu.".replace(".", ",", 1)
        if self.critical:
            return f"Czujniki krytyczne: {len(self.critical)}. Muszą działać w każdej rundzie. Maksymalnie {self.ceiling} rund."
        return (
            "Brak czujników krytycznych. Średnia liczba czujników na punkt: "+f"{self.average:.2f}".replace(".",","))


def diagnose(sim):
    # Suma prefiksu i sufiksu daje pokrycie po usunięciu jednego sensora.
    prefix = [0]
    names = [name for name in sim.masks if name in sim.active]
    for name in names:
        prefix.append(prefix[-1] | sim.masks[name])
    def percent(mask):
        return mask.bit_count()*100/sim.total
    maximum = percent(prefix[-1])
    avg = sum(sim.masks[name].bit_count() for name in names)/sim.total
    if maximum < sim.config.threshold:
        return Diagnosis(maximum, {}, 0, avg)
    suffix = 0
    critical = {}
    for i,name in reversed(list(enumerate(names))):
        remaining = percent(prefix[i] | suffix)
        if remaining < sim.config.threshold:
            critical[name] = remaining
        suffix |= sim.masks[name]
    ceiling = min((Fraction(sim.energy[k]) // Fraction(sim.cost) for k in critical),default=None)
    return Diagnosis(maximum, critical, ceiling, avg)
