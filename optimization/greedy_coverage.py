from .base import rounds


def choose(p, alive, energy):
    candidates = alive.copy()
    selected = []
    union = 0
    while not p.enough(union):
        p.check()
        # Przy remisie pierwszeństwo ma wcześniejszy sensor.
        i = max(candidates, key=lambda j: (p.masks[j] & ~union).bit_count())
        candidates.remove(i)
        selected.append(i)
        union |= p.masks[i]
    return selected


def solve(p):
    return rounds(p, choose)
