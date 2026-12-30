"""Tekstowy zapis geometrii i warunków początkowych symulacji."""
from configparser import ConfigParser, Error
from io import StringIO
from pathlib import Path

from core.network import Grid, Network, Sensor
from .simulator import Config


def coordinates(values):
    return " ".join(str(x) for x in values)


def geometry_text(net):
    sensors = []
    for s in net.sensors:
        values = [s.x, s.y, s.radius]
        if s.energy is not None:
            values.append(s.energy)
        sensors.append(f"{s.id} = {coordinates(values)}")
    pois = [f"P{i} = {coordinates(p)}" for i,p in enumerate(net.pois,1)]
    return "\n".join(sensors), "\n".join(pois)


def serialize(net, cfg):
    sensors, pois = geometry_text(net)
    return f"""[siec]
kolumny = {net.grid.columns}
wiersze = {net.grid.rows}
krok = {net.grid.step}
energia = {cfg.energy}
koszt_pracy = {cfg.active_cost}
koszt_snu = {cfg.sleep_cost}
prog = {cfg.threshold}

[czujniki]
{sensors}

[poi]
{pois}
"""


def numbers(text, counts, name):
    parts = text.replace(",",".").split()
    try:
        if len(parts) in counts:
            return tuple(map(float, parts))
    except ValueError:
        pass
    raise ValueError(f"Sprawdź współrzędne i parametry w polu {name}.")


def read_sections(text):
    parser = ConfigParser(interpolation=None, delimiters=("=",))
    parser.optionxform = str
    try:
        parser.read_file(StringIO(text), source="konfiguracja")
    except Error as exc:
        raise ValueError(f"Błędny format pliku. {exc}") from None
    if parser.defaults() or set(parser.sections()) - {"siec","czujniki","poi"}:
        raise ValueError("Dopuszczalne sekcje to [siec], [czujniki] i [poi].")
    return parser


def geometry(grid, sections):
    sensors = tuple(Sensor(k,*numbers(v,(3,4),k)) for k,v in sections["czujniki"].items())
    pois = tuple(numbers(v,(2,),k) for k,v in sections["poi"].items()) if "poi" in sections else ()
    return Network(grid,sensors,pois)


def parse(text):
    parser = read_sections(text)
    try:
        fields = parser["siec"]
        keys = {"kolumny","wiersze","krok","energia","koszt_pracy","koszt_snu","prog"}
        extra = set(fields) - keys
        if extra:
            raise ValueError("Nieznane pola sieci: "+", ".join(sorted(extra)))

        def value(key):
            return numbers(fields[key], (1,), key)[0]

        grid = Grid(int(fields["kolumny"]), int(fields["wiersze"]), value("krok"))
        cfg = Config(value("energia"), value("koszt_pracy"), value("koszt_snu"), value("prog"))
        return geometry(grid,parser), cfg
    except KeyError as exc:
        raise ValueError(f"Brak pola lub sekcji {exc}.") from None


def load_scenario(path):
    return parse(Path(path).read_text(encoding="utf-8-sig"))
