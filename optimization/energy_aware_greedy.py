from .base import rounds


def choose(p, alive, energy):
    candidates = alive.copy()
    selected = []
    union = 0
    while not p.enough(union):
        p.check()
        # Mianownik E_max jednakowy dla wszystkich, nie zmienia kolejności.
        def score(j):
            gain = (p.masks[j] & ~union).bit_count()
            return gain * energy[j]
        i = max(candidates, key=score)
        candidates.remove(i)
        selected.append(i)
        union |= p.masks[i]
    return selected


def solve(p):
    return rounds(p, choose)
