"""Wspólny układ wykresów dla Tkintera i eksportu do SVG."""
from html import escape
from pathlib import Path

GROUPS = (
    (("rounds","Średnia liczba rund"),("elapsed","Czas obliczeń (s)"),("sd","Odch. standardowe")),
    (("coverage","Pokrycie (%)"),("active","Aktywne czujniki"),("used","Zużyta energia")),
)
INK = "#18354c"
MUTED = "#546d80"
COLORS = ("#006c61", "#476578", "#476578")


def number(value, key):
    if value is None:
        return "—"
    digits = 5 if key == "elapsed" else 2
    return f"{value:.{digits}f}".replace(".",",")


def chart(c, rows, group, threshold):
    c.delete("all")
    w,h = c.winfo_width(), c.winfo_height()
    if w < 700 or h < 190:
        return
    def text(x,y,value,color=INK,bold=False,anchor="w"):
        c.create_text(x,y,text=value,fill=color,anchor=anchor,
                      font=("Segoe UI", -13, "bold" if bold else "normal"))
    if not rows:
        text(w/2,h/2,"Uruchom serię, aby porównać metody.",MUTED,anchor="center")
        return
    rows = sorted(rows,key=lambda row:-row["rounds"])
    left = 173
    stride = min(58,(h-78)/len(rows))
    usable = w-left-12
    widths = [usable*.38,usable*.32,usable*.30]
    text(12,21,"Algorytm",MUTED,True)
    for i,row in enumerate(rows):
        y = 44+(i+.5)*stride
        if i%2==0:
            c.create_rectangle(0,y-stride/2,w,y+stride/2,fill="#f5f8f9",outline="")
        text(12,y,row["method"])
    for j,(key,title) in enumerate(GROUPS[group]):
        x = left+sum(widths[:j])
        end = x+widths[j]-14
        bar = end-x-(72 if key=="elapsed" else 65)
        maximum = 100 if key=="coverage" else max((r[key] or 0) for r in rows) or 1
        if key=="rounds":
            maximum = max((row.get("maximum") or 0 for row in rows),default=0) or maximum
        text(x,21,title,COLORS[j],True)
        for i,row in enumerate(rows):
            y = 44+(i+.5)*stride
            value = row[key]
            if value is not None:
                pos = x+bar*value/maximum
                c.create_rectangle(x,y-1,x+bar,y+1,fill="#dce6e9",outline="")
                if key=="rounds":
                    low = x+bar*row.get("minimum",value)/maximum
                    high = x+bar*row.get("maximum",value)/maximum
                    c.create_rectangle(low,y-3,high,y+3,fill="#65b6ab",outline="")
                    c.create_rectangle(pos-4,y-6,pos+4,y+6,fill=COLORS[0],outline="")
                elif value>0:
                    c.create_rectangle(x,y-3,pos,y+3,fill=COLORS[j],outline="")
                if key=="coverage":
                    mark=x+bar*threshold/100
                    c.create_rectangle(mark-1,y-8,mark+1,y+8,fill="#c05c19",outline="")
            text(end,y,number(value,key),anchor="e")
    note = ("Ciemny znacznik pokazuje średnią rund, a jasny odcinek zakres od minimum do maksimum."
            if not group else f"Pomarańczowy znacznik oznacza wymagane pokrycie {threshold:g}%.")
    text(12,h-16,note,MUTED)


class SVG:
    def __init__(self):
        self.items = []

    def winfo_width(self):
        return 1160

    def winfo_height(self):
        return 410

    def delete(self, tag):
        self.items.clear()

    def create_rectangle(self,x,y,x2,y2,fill,outline):
        self.items.append(f'<rect x="{x}" y="{y}" width="{x2-x}" height="{y2-y}" fill="{fill}"/>')

    def create_text(self,x,y,text,fill,anchor,font):
        align = {"w":"start","e":"end","center":"middle"}[anchor]
        self.items.append(f'<text x="{x}" y="{y+4}" text-anchor="{align}" fill="{fill}" font-weight="{font[2]}">{escape(str(text))}</text>')


def save_chart(path,rows,threshold,caption):
    canvas = SVG()
    parts = ['<svg xmlns="http://www.w3.org/2000/svg" width="1160" height="916" viewBox="0 0 1160 916" font-family="DejaVu Sans" font-size="13">',
             '<rect width="100%" height="100%" fill="white"/>',
             f'<text x="12" y="28" fill="{INK}" font-size="19" font-weight="bold">Porównanie algorytmów</text>',
             f'<text x="12" y="52">{escape(caption)}</text>',
             f'<text x="12" y="73">Próby zatrzymane przez limit rund: {sum(r["limited"] for r in rows)}. Wyniki tych prób są dolnymi oszacowaniami.</text>']
    for i in range(2):
        chart(canvas, rows, i, threshold)
        parts.extend([f'<g transform="translate(0 {86+410*i})">',*canvas.items,'</g>'])
    Path(path).write_text("\n".join(parts+["</svg>"]),encoding="utf-8")
