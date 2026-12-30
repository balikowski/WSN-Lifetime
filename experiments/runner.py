"""Porównanie metod na wspólnych instancjach, niezależne od Tkintera."""
from dataclasses import dataclass, replace, asdict
from statistics import mean, stdev
from time import perf_counter
from core.generator import generate
from simulation.simulator import Simulator
from optimization.registry import optimize


@dataclass(frozen=True)
class Result:
    method: str
    instance: int
    trial: int
    network_seed: str
    algorithm_seed: int
    rounds: int
    limited: bool
    elapsed: float
    used: float
    active: float | None
    coverage: float | None
    parameters: dict


def run(net, config, options, repeats, limit, seed=None, instances=1, cancel=None):
    if not options or not 1 <= repeats <= 1000 or not 1 <= instances <= 100:
        raise ValueError("Wybierz metody, 1–1000 powtórzeń i 1–100 sieci.")
    if seed is None and instances != 1:
        raise ValueError("Dla wielu sieci podaj ziarno.")
    if seed is not None and not net.sensors:
        raise ValueError("Najpierw wygeneruj sieć z czujnikami.")

    def check():
        if cancel and cancel.is_set():
            raise InterruptedError

    for index in range(instances):
        check()
        network = net
        if seed is not None:
            random_net = generate(net.grid,len(net.sensors),net.sensors[0].radius,seed+index)
            network = replace(net,sensors=tuple(replace(s,x=r.x,y=r.y)
                                                 for s,r in zip(net.sensors,random_net.sensors)))
        radii = {s.radius for s in network.sensors}
        params = dict(asdict(network.grid), count=len(network.sensors),
                      radius=next(iter(radii)) if len(radii)==1 else None,
                      **asdict(config))
        # Przy pustym ziarnie w GUI współrzędne pozwalają odtworzyć układ.
        params["positions"] = " ".join(f"{s.id}({s.x},{s.y})" for s in network.sensors)
        params["poi"] = " ".join(map(str,network.pois))
        params["radii"] = " ".join(f"{s.id}={s.radius}" for s in network.sensors)
        params["batteries"] = " ".join(f"{s.id}={s.initial(config)}" for s in network.sensors)
        for trial in range(repeats):
            for name,base in options.items():
                check()
                opt = replace(base, limit=limit, seed=base.seed+trial)
                start = perf_counter()
                problem,plan = optimize(name,network,config,opt,cancel)
                elapsed = perf_counter()-start
                sim = Simulator(network,config)
                initial = sim.remaining
                for row in plan:
                    check()
                    sim.select(problem.decode(row))
                    if not sim.step():
                        raise RuntimeError(f"Błędna runda metody {name}")
                limited = not sim.reason and len(plan)==limit
                if not limited and not sim.reason:
                    raise RuntimeError(f"Niepełny harmonogram metody {name}")
                history = sim.history
                yield Result(name,index+1,trial+1,"aktualna" if seed is None else str(seed+index),
                             opt.seed,len(history),limited,elapsed,initial-sim.remaining,
                             mean(r.active_count for r in history) if history else None,
                             mean(r.coverage for r in history) if history else None,
                             {**params,**asdict(opt)})


def summarize(results):
    groups = {}
    for r in results:
        groups.setdefault(r.method,[]).append(r)
    rows = []
    for name, group in groups.items():
        times = [r.rounds for r in group]
        def avg(key):
            values = [getattr(r,key) for r in group if getattr(r,key) is not None]
            return mean(values) if values else None
        rows.append(dict(method=name,n=len(group),rounds=mean(times),
                         sd=stdev(times) if len(times)>1 else None,
                         minimum=min(times),maximum=max(times),
                         limited=sum(r.limited for r in group),elapsed=avg("elapsed"),
                         used=avg("used"),active=avg("active"),coverage=avg("coverage")))
    return rows
