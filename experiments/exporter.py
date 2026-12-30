import csv
from dataclasses import asdict
from .runner import summarize


def export(path,results,summary=False):
    if not results:
        raise ValueError("Brak wyników.")
    def details():
        for result in results:
            row = asdict(result)
            params = row.pop("parameters")
            row["limited"] = int(row["limited"])
            yield {**row, **params}
    rows = summarize(results) if summary else details()
    with open(path,"w",encoding="utf-8-sig",newline="") as stream:
        writer = csv.writer(stream,delimiter=";")
        for i,row in enumerate(rows):
            if i==0:
                writer.writerow(row.keys())
            writer.writerow(str(round(x,8)).replace(".",",") if isinstance(x,float)
                            else x for x in row.values())
