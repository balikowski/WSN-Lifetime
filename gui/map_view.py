"""Warstwy mapy na wspólnym Canvas, od tła do opisów."""
from math import hypot
from core.network import Network

BG = "#ffffff"
RANGE = "#66b0a7"
SENSOR = "#174d66"


def draw(canvas, network: Network, ranges: bool, labels: bool, sim=None, critical=()):
    canvas.delete("all")
    w, h = canvas.winfo_width(), canvas.winfo_height()
    if w < 100 or h < 100:
        return
    g = network.grid
    scale = min((w - 96) / g.width, (h - 96) / g.height)
    left, top = (w - g.width * scale) / 2, (h - g.height * scale) / 2
    right, bottom = w - left, h - top
    step = g.step * scale
    points = [(s, left+s.x*scale, top+s.y*scale) for s in network.sensors]
    canvas.create_rectangle(left, top, right, bottom, fill="#f7fafc", outline="")
    if ranges:
        # Gdy jeden dysk obejmuje całe pole, nie rysujemy ogromnej elipsy.
        circles = []
        full = False
        for sensor, x, y in points:
            if sim and sensor.id not in sim.active:
                continue
            r = sensor.radius * scale
            if r >= hypot(max(x-left, right-x), max(y-top, bottom-y)):
                full = True
            else:
                circles.append((x-r, y-r, x+r, y+r))
        if full:
            canvas.create_rectangle(left, top, right, bottom, fill="#dcf2eb", outline="")
        else:
            for box in circles:
                canvas.create_oval(*box, fill="#dcf2eb", outline="", tags="disk")
    for i in range(g.columns + 1):
        x = left + i * step
        canvas.create_line(x, top, x, bottom, fill="#c6d9df" if i % 5 == 0 else "#dce7ed")
    for j in range(g.rows + 1):
        y = top + j * step
        canvas.create_line(left, y, right, y, fill="#c6d9df" if j % 5 == 0 else "#dce7ed")
    if ranges:
        for box in circles:
            canvas.create_oval(*box, outline=RANGE, width=1, tags="range")
        # Cztery maski przycinają wypełnienia i obrysy. Znaczniki i napisy
        # trafiają nad maski, więc pozostają czytelne także na brzegu.
        for rect in ((0,0,w,top), (0,bottom,w,h), (0,0,left,h), (right,0,w,h)):
            canvas.create_rectangle(*rect, fill=BG, outline="", tags="clip")
    canvas.create_rectangle(left, top, right, bottom, outline="#829bb1", tags="border")
    canvas.create_text(w/2, bottom+25, text=f"{g.width:g} m", fill="#435b70")
    canvas.create_text(left-28, h/2, text=f"{g.height:g} m", angle=90, fill="#435b70")
    if sim and network.pois:
        covered = 0
        for name in sim.active:
            covered |= sim.masks[name]
        for i,(px,py) in enumerate(network.pois):
            x,y = left+px*scale,top+py*scale
            color = "#007950" if covered & (1<<i) else "#c42131"
            canvas.create_polygon(x,y-8,x+8,y,x,y+8,x-8,y,fill=color,outline=BG,tags="poi")
            if labels:
                canvas.create_text(x,y+15,text=f"P{i+1}",fill=color,tags="poi_label")
    for sensor, x, y in points:
        color = {"ACTIVE": SENSOR, "SLEEP": "#d68a15", "DEAD": "#88939e"}[sim.state(sensor.id)] if sim else SENSOR
        canvas.create_oval(x-5, y-5, x+5, y+5, fill=color, outline=BG, width=1.5, tags="sensor")
        if sensor.id in critical:
            canvas.create_oval(x-8,y-8,x+8,y+8,outline="#b73e32",width=2,tags="critical")
        if labels:
            canvas.create_text(x, y-14, text=sensor.id, fill="#9c3025" if sensor.id in critical else "#112d50",
                               font=("Segoe UI", -12, "bold"), tags="label")
    return {s.id: (x, y) for s, x, y in points}
