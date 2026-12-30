"""Porównanie sześciu metod z niezależnym odtworzeniem planów."""
from core.generator import generate, Grid
from simulation.simulator import Config
from optimization.registry import METHODS, optimize
from optimization.objective import evaluate


def compare(radius):
    print(f"Promień {radius} m")
    network = generate(Grid(20,20,5),15,radius,42)
    config = Config()
    for name in METHODS:
        problem, plan = optimize(name, network, config)
        verified = evaluate(network, config, map(problem.decode,plan))
        if verified != len(plan):
            raise RuntimeError(f"Błąd weryfikacji {name}")
        print(f"{name:24} {verified:5} rund")


if __name__ == "__main__":
    compare(24)
    compare(42)
