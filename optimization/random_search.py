from .base import rounds


def choose(p, alive, energy):
    best = alive
    order = alive.copy()
    for _ in range(p.opt.samples):
        p.check()
        p.rng.shuffle(order)
        union = 0
        for size,i in enumerate(order,1):
            if size >= len(best):
                break
            union |= p.masks[i]
            if p.enough(union):
                best = order[:size]
                break
    return best


def solve(p):
    return rounds(p, choose)
