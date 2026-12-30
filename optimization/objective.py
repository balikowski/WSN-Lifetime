from simulation.simulator import Simulator


def evaluate(network, config, schedule):
    """Liczba kolejnych poprawnych rund z podanego harmonogramu zbiorów ID."""
    sim = Simulator(network, config)
    for selected in schedule:
        if sim.reason:
            break
        sim.select(selected)
        if not sim.step():
            break
    return len(sim.history)
