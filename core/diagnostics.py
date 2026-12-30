"""Diagnostyka geometrii sieci przed pierwszą rundą."""
from dataclasses import dataclass
from core.coverage import N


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
    for mask in sim.masks.values():
        prefix.append(prefix[-1] | mask)
    def percent(mask):
        return mask.bit_count()*100/(N*N)
    maximum = percent(prefix[-1])
    avg = sum(mask.bit_count() for mask in sim.masks.values())/(N*N)
    if maximum < sim.config.threshold:
        return Diagnosis(maximum, {}, 0, avg)
    suffix = 0
    critical = {}
    for i,name in reversed(list(enumerate(sim.masks))):
        remaining = percent(prefix[i] | suffix)
        if remaining < sim.config.threshold:
            critical[name] = remaining
        suffix |= sim.masks[name]
    ceiling = int(next(iter(sim.energy.values())) // sim.cost) if critical else None
    return Diagnosis(maximum, critical, ceiling, avg)
