from .schedule import covers, play


def solve(p):
    pool = covers(p)
    if not pool:
        return []
    opt, rng = p.opt, p.rng
    width = min(16,opt.limit)
    population = [[pool[0]]*width]
    population.extend(rng.choices(pool,k=width) for _ in range(opt.population-1))
    best = []
    for generation in range(opt.generations):
        scores = []
        for genes in population:
            plan = play(p, genes)
            scores.append(len(plan))
            if len(plan) > len(best):
                best = plan
            if len(best) == opt.limit or len(pool) == 1:
                return best

        def tournament():
            indices = rng.sample(range(len(population)),3)
            return population[max(indices,key=scores.__getitem__)]

        # Elityzm, krzyżowanie jednopunktowe, mutacja każdego genu.
        children = [population[scores.index(max(scores))]]
        while len(children) < opt.population:
            a,b = tournament(),tournament()
            cut = rng.randrange(1,width)
            child = a[:cut]+b[cut:]
            for i in range(width):
                if rng.random() < opt.mutation:
                    child[i] = rng.choice(pool)
            children.append(child)
        population = children
    return best
