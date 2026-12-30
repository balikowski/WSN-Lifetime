from . import (all_active, random_search, greedy_coverage, energy_aware_greedy,
               simulated_annealing, genetic_algorithm)
from .base import Problem, Options

METHODS = {
    "All Active": all_active.solve,
    "Random Search": random_search.solve,
    "Greedy Coverage": greedy_coverage.solve,
    "Energy-Aware Greedy": energy_aware_greedy.solve,
    "Simulated Annealing": simulated_annealing.solve,
    "Genetic Algorithm": genetic_algorithm.solve,
}


def optimize(name, network, config, options=Options(), cancel=None):
    problem = Problem(network, config, options, cancel)
    return problem, METHODS[name](problem)
