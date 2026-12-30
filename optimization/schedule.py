"""Wspólne kodowanie harmonogramów dla SA i GA."""
from .greedy_coverage import choose


def covers(p):
    # Każdy gen wskazuje kompletny zestaw spełniający próg.
    ids = p.alive(p.initial)
    if not p.enough(p.union(ids)):
        return []
    first = choose(p, ids, None)
    pool = dict.fromkeys([sum(1<<i for i in first)])
    for _ in range(p.opt.samples):
        p.check()
        p.rng.shuffle(ids)
        union = row = 0
        for i in ids:
            row |= 1<<i
            union |= p.masks[i]
            if p.enough(union):
                pool[row] = None
                break
    return list(pool)


def play(p, genes):
    """Powtarzaj cykl, zastępując niewykonalne wiersze innymi z cyklu."""
    energy = p.initial.copy()
    alive = sum(1<<i for i in p.alive(energy))
    plan = []
    for t in range(p.opt.limit):
        p.check()
        for offset in range(len(genes)):
            row = genes[(t+offset) % len(genes)]
            if row & alive == row:
                break
        else:
            # Gdy cykl nie wystarcza, wykorzystaj pozostałe sprawne sensory.
            remaining = p.alive(energy)
            if not p.enough(p.union(remaining)):
                break
            row = alive
        plan.append(row)
        for i,e in enumerate(energy):
            if e >= p.cost:
                energy[i] -= p.cost if row & (1<<i) else p.sleep
                if energy[i] < p.cost:
                    alive &= ~(1<<i)
    return plan
