"""Przykład powtarzalnej serii bez otwierania GUI."""
from pathlib import Path
from core.generator import generate, Grid
from simulation.simulator import Config
from optimization.registry import METHODS, Options
from experiments.runner import run, summarize
from experiments.exporter import export


def main():
    network = generate(Grid(20,20,5),15,42,42)
    options = {name: Options() for name in METHODS}
    results = list(run(network,Config(),options,3,2000))
    for row in summarize(results):
        print(f"{row['method']:24} {row['rounds']:7.2f} rund  SD {row['sd']:.2f}")
    folder = Path("results")
    folder.mkdir(exist_ok=True)
    export(folder/"proby.csv",results)
    export(folder/"statystyki.csv",results,True)


if __name__ == "__main__":
    main()
