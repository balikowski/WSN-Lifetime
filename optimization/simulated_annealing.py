from math import exp
from .schedule import covers, play


def solve(p):
    pool = covers(p)
    if not pool:
        return []
    rng = p.rng
    genes = [pool[0]]*min(16,p.opt.limit)
    current = best = play(p, genes)
    temperature = p.opt.temperature
    for _ in range(p.opt.iterations):
        if len(best) == p.opt.limit or len(pool) == 1:
            break
        candidate = genes.copy()
        candidate[rng.randrange(len(genes))] = rng.choice(pool)
        plan = play(p, candidate)
        delta = len(plan) - len(current)
        if delta >= 0 or rng.random() < exp(delta/max(temperature,1e-12)):
            genes, current = candidate, plan
        if len(plan) > len(best):
            best = plan
        temperature *= p.opt.cooling
    return best
