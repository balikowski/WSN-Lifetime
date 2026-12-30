"""Tabela ukończonych rund jednego uruchomienia do Excela i pandas."""
import csv
from decimal import Decimal
from pathlib import Path
from tempfile import NamedTemporaryFile
from simulation.simulator import Simulator


def number(value):
    if value is None:
        return ""
    return str(value).replace(".", ",")


def save_run(path, sim, method, parameters, network_seed, elapsed, planned, selections):
    if not sim.history and not sim.reason:
        raise ValueError("Uruchom przynajmniej jedną rundę.")
    if len(selections) != len(sim.history):
        raise ValueError("Historia nie odpowiada zapisanym wyborom czujników.")
    grid, sensors = sim.network.grid, sim.network.sensors
    cfg = sim.config
    initial = sum(sim.initial.values(),Decimal(0))
    radii = {s.radius for s in sensors}
    status = "częściowy" if not sim.reason else "zakończony"
    if sim.reason.startswith("Osiągnięto limit"):
        status = "limit rund"
    params = {
        "metoda":method, "status":status, "ukończone_rundy":len(sim.history),
        "długość_planu":planned, "czas_planowania_s":number(elapsed),
        "powód_zakończenia":sim.reason, "kolumny":grid.columns, "wiersze":grid.rows,
        "bok_pola_m":number(grid.step), "czujniki":len(sensors),
        "promień_m":number(next(iter(radii))) if len(radii)==1 else "",
        "liczba_poi":len(sim.network.pois),
        "ziarno_sieci":network_seed, "wymagane_pokrycie_pct":number(cfg.threshold),
        "energia_na_czujnik":number(cfg.energy), "koszt_pracy":number(cfg.active_cost),
        "koszt_snu":number(cfg.sleep_cost),
        **{key:number(val) for key,val in parameters.items()}
    }
    replay = Simulator(sim.network,cfg)
    path = Path(path)
    tmp = None
    try:
        with NamedTemporaryFile("w",dir=path.parent,delete=False,encoding="utf-8-sig",newline="") as file:
            tmp = Path(file.name)
            writer = csv.writer(file,delimiter=";")
            writer.writerow(["runda","pokrycie_pct","liczba_aktywnych","aktywne_id",
                             "energia_pozostała","zużycie_rundy","zużycie_narastająco",*params,
                             *(f"{s.id}_bateria" for s in sensors)])
            previous = initial
            for r,ids in zip(sim.history,selections):
                replay.select(ids.split())
                if not replay.step() or replay.history[-1] != r:
                    raise ValueError(f"Niezgodny przebieg rundy {r.number}.")
                after = sum(replay.energy.values(),Decimal(0))
                writer.writerow([r.number,number(r.coverage),r.active_count,ids,
                                 number(after),number(previous-after),number(initial-after),*params.values(),
                                 *map(number,replay.energy.values())])
                previous = after
            if not sim.history:
                ids = " ".join(k for k in sim.energy if k in sim.active)
                writer.writerow(["",number(sim.coverage),len(sim.active),ids,number(initial),0,0,*params.values(),
                                 *map(number,sim.initial.values())])
        tmp.replace(path)
    finally:
        if tmp is not None:
            tmp.unlink(missing_ok=True)
