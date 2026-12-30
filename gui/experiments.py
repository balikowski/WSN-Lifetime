import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from queue import Queue, Empty
from threading import Event, Thread
from optimization.registry import METHODS
from .parameters import read_options
from experiments.runner import run, summarize
from experiments.exporter import export

from .charts import chart, save_chart

COLUMNS = [("method","Metoda",170),("n","N",40),("rounds","Śr. rund",75),
           ("sd","Odch.",64),("minimum","Min",55),("maximum","Maks",55),
           ("limited","Limit",55),("elapsed","Czas (s)",85),("used","Energia",86),
           ("active","Aktywne",78),("coverage","Pok. (%)",78)]


def fmt(value,key):
    if value is None:
        return "—"
    if key=="elapsed":
        return f"{value:.5f}"
    return f"{value:.2f}" if isinstance(value,float) else str(value)


class Experiments(tk.Toplevel):
    def __init__(self,app):
        super().__init__(app)
        self.title("Eksperymenty")
        self.transient(app)
        self.minsize(960,600)
        self.geometry(f"1050x{min(740,max(580,self.winfo_screenheight()-115))}")
        self.stats = []
        self.app = app
        self.net,self.cfg = app.sim.network,app.sim.config
        self.results = []
        self.pending = None
        self.token = Event()
        self.protocol("WM_DELETE_WINDOW",self.close)
        body = ttk.Frame(self,padding=22)
        body.pack(fill="both",expand=True)
        header = ttk.Frame(body)
        header.pack(fill="x")
        ttk.Label(header,text="Porównanie algorytmów",font=("Segoe UI",-21,"bold")).pack(side="left")
        radii = {s.radius for s in self.net.sensors}
        radius = f"promień {next(iter(radii)):g} m" if len(radii)==1 else "różne promienie"
        target = f"{len(self.net.pois)} POI" if self.net.pois else "powierzchnia"
        self.caption = f"{len(self.net.sensors)} czujników, {radius}, {target}, próg {self.cfg.threshold:g}%"
        ttk.Label(header,text=self.caption).pack(side="right")
        self.insight = ttk.Label(body,style="Quiet.TLabel")
        self.insight.pack(anchor="w",pady=(7,5))
        self.insight.configure(text=app.report.summary())
        checks = ttk.Frame(body)
        checks.pack(fill="x",pady=8)
        self.controls = []
        self.flags = {}
        for col in range(3):
            checks.columnconfigure(col,weight=1)
        for i,name in enumerate(METHODS):
            flag = self.flags[name] = tk.BooleanVar(self,True)
            box = ttk.Checkbutton(checks,text=name,variable=flag)
            box.grid(row=i//3,column=i%3,sticky="w",padx=(0,30))
            self.controls.append(box)
        actions = ttk.Frame(body)
        actions.pack(fill="x",pady=4)
        self.extra = ttk.Frame(body)
        self.randomize = tk.BooleanVar(self,False)
        check = ttk.Checkbutton(self.extra,text="Nowe sieci",variable=self.randomize,command=self.mode)
        check.pack(side="left")
        self.controls.append(check)
        self.entries = []
        for label,default in [("Sieci",3),("Ziarno sieci",42),("Powtórzenia",3),("Limit rund",2000)]:
            parent = actions if label=="Powtórzenia" else self.extra
            ttk.Label(parent,text=label).pack(side="left",padx=(4,6))
            field = ttk.Entry(parent,width=7)
            field.insert(0,str(default))
            field.pack(side="left",padx=(0,10))
            self.entries.append(field)
        self.controls.extend(self.entries)
        self.mode()
        self.more = ttk.Button(actions,text="Więcej ustawień",command=self.expand)
        self.more.pack(side="left")
        self.controls.append(self.more)
        self.go = ttk.Button(actions,text="Uruchom serię",command=self.start,style="Run.TButton")
        self.go.pack(side="right")
        self.stop = ttk.Button(actions,text="Przerwij",command=self.token.set)
        self.progress = ttk.Progressbar(actions,length=95)
        self.status = ttk.Label(actions,text="")
        self.status.pack(side="right",padx=10)
        self.tabs = ttk.Notebook(body)
        self.tabs.pack(fill="both",expand=True,pady=(10,4))
        self.canvases = []
        for title in ("Czas życia i obliczeń","Pokrycie i energia"):
            c = tk.Canvas(self.tabs,bg="white",height=270,width=850,highlightthickness=0)
            self.tabs.add(c,text=title)
            self.canvases.append(c)
            c.bind("<Configure>",self.draw)
            c.bind("<Map>",self.draw)
        self.tabs.bind("<<NotebookTabChanged>>",self.draw)
        details = ttk.Frame(self.tabs)
        self.tabs.add(details,text="Tabela wyników")
        self.table = ttk.Treeview(details,columns=[k for k,_,_ in COLUMNS],show="headings",height=6)
        for key,text,width in COLUMNS:
            self.table.heading(key,text=text)
            self.table.column(key,width=width,anchor="w" if key=="method" else "e")
        self.table.pack(fill="both",expand=True)
        ttk.Label(details,text="Limit oznacza liczbę prób zakończonych przez limit rund.").pack(anchor="w",pady=5)
        footer = ttk.Frame(body)
        footer.pack(fill="x")
        self.note = ttk.Label(footer,text="Seria użyje sieci z mapy.")
        self.note.pack(side="left")
        save = ttk.Menubutton(footer,text="Eksportuj ▾",state="disabled")
        menu = tk.Menu(save,tearoff=False)
        menu.add_command(label="Wykresy (SVG)",command=self.save_svg)
        menu.add_command(label="Statystyki (CSV)",command=lambda:self.save(True))
        menu.add_command(label="Wszystkie próby (CSV)",command=lambda:self.save(False))
        save.configure(menu=menu)
        save.pack(side="right")
        self.save_buttons = [save]
        self.grab_set()

    def expand(self):
        if self.extra.winfo_manager():
            self.extra.pack_forget()
            self.more.configure(text="Więcej ustawień")
        else:
            self.extra.pack(fill="x",before=self.tabs,pady=4)
            self.more.configure(text="Ukryj ustawienia")

    def save_svg(self):
        path = filedialog.asksaveasfilename(parent=self,defaultextension=".svg",
                filetypes=[("Wykresy SVG","*.svg")],initialfile="porownanie.svg")
        if path:
            try:
                caption = f"{self.caption}  •  {self.status.cget('text')}  •  {self.context}"
                save_chart(path,self.stats,self.cfg.threshold,caption)
            except OSError as exc:
                messagebox.showerror("Eksport",str(exc),parent=self)

    def mode(self):
        if hasattr(self,"note") and not self.results and self.pending is None:
            self.insight.configure(text="" if self.randomize.get() else self.app.report.summary())
            self.note.configure(text="Seria użyje nowych sieci." if self.randomize.get() else "Seria użyje sieci z mapy.")
        for entry in self.entries[:2]:
            entry.configure(state="normal" if self.randomize.get() else "disabled")

    def start(self):
        try:
            fresh = self.randomize.get()
            instances = int(self.entries[0].get()) if fresh else 1
            seed = int(self.entries[1].get()) if fresh else None
            repeats,limit = (int(e.get()) for e in self.entries[2:])
            selected = {}
            for name,flag in self.flags.items():
                if flag.get():
                    fields = dict(self.app.settings[name],limit=self.entries[3])
                    selected[name] = read_options(name,fields)
            if not selected or not 1<=instances<=100 or not 1<=repeats<=1000:
                raise ValueError("Wybierz metody, 1–100 sieci i 1–1000 powtórzeń.")
            if fresh and not self.net.sensors:
                raise ValueError("Najpierw wygeneruj czujniki.")
        except ValueError as exc:
            if not self.extra.winfo_manager():
                self.expand()
            messagebox.showerror("Parametry serii",str(exc),parent=self)
            return
        self.context = (f"Sieci: {instances}, ziarno: {seed}" if fresh else "Sieć z mapy") + f", limit: {limit} rund"
        self.current_network = not fresh
        self.total = instances*repeats*len(selected)
        self.progress.configure(value=0,maximum=self.total)
        self.status.configure(text=f"0 / {self.total}")
        self.results.clear()
        self.update_results()
        for widget in self.controls+[self.go]+self.save_buttons:
            widget.configure(state="disabled")
        self.go.pack_forget()
        self.stop.pack(side="right")
        self.progress.pack(side="right",padx=6)
        self.token.clear()
        self.queue = Queue()
        args = (self.net,self.cfg,selected,repeats,limit,seed,instances,self.token)
        output = self.queue

        def worker():
            try:
                for result in run(*args):
                    output.put(result)
                output.put("Gotowe")
            except InterruptedError:
                output.put("Przerwano")
            except Exception as exc:
                output.put(exc)

        Thread(target=worker,daemon=True).start()
        self.pending = self.after(80,self.poll)

    def poll(self):
        self.pending = None
        for _ in range(500):
            try:
                item = self.queue.get_nowait()
            except Empty:
                break
            if isinstance(item,(str,Exception)):
                self.update_results()
                if not self.results:
                    self.insight.configure(text="Brak ukończonych prób.")
                self.stop.pack_forget()
                self.progress.pack_forget()
                self.go.pack(side="right")
                for widget in self.controls+[self.go]:
                    widget.configure(state="normal")
                self.mode()
                if self.results:
                    for widget in self.save_buttons:
                        widget.configure(state="normal")
                if isinstance(item,Exception):
                    messagebox.showerror("Eksperyment",str(item),parent=self)
                    item = "Błąd"
                self.status.configure(text=f"{item}  {len(self.results)}/{self.total}")
                return
            self.results.append(item)
        self.status.configure(text=f"{len(self.results)} / {self.total}")
        self.update_results()
        self.pending = self.after(160,self.poll)

    def update_results(self):
        self.progress.configure(value=len(self.results))
        self.stats = sorted(summarize(self.results),key=lambda row:-row["rounds"])
        if self.stats:
            first,last = self.stats[0],self.stats[-1]
            if any(row["limited"] for row in self.stats):
                insight = "Część prób osiągnęła limit. Zwiększ go, aby zmierzyć pełny czas życia."
            elif all(row["maximum"]==0 for row in self.stats):
                insight = "Żadna z ukończonych prób nie osiągnęła wymaganego pokrycia na starcie."
            elif first["rounds"]==last["rounds"] and len(self.stats)>1:
                insight = f"Równa średnia ({first['rounds']:.2f} rund). "
                if self.current_network and self.app.report.critical:
                    insight += self.app.report.summary()
            else:
                leaders = [r["method"] for r in self.stats if r["rounds"]==first["rounds"]]
                best = leaders[0] if len(leaders)==1 else f"Remis {len(leaders)} metod"
                insight = f"Najwyższa średnia z ukończonych prób: {best}   /   {first['rounds']:.2f} rund"
            self.insight.configure(text=insight)
        else:
            self.insight.configure(text="Trwają obliczenia…")
        limited = sum(row["limited"] for row in self.stats)
        warning = f"   •   Próby ucięte limitem: {limited}" if limited else ""
        self.note.configure(text=self.context+warning)
        for item in self.table.get_children():
            self.table.delete(item)
        for row in self.stats:
            self.table.insert("","end",values=[fmt(row[k],k) for k,_,_ in COLUMNS])
        self.draw()

    def draw(self,event=None):
        for i,c in enumerate(self.canvases):
            if c.winfo_ismapped():
                chart(c,self.stats,i,self.cfg.threshold)

    def save(self,summary):
        path = filedialog.asksaveasfilename(parent=self,defaultextension=".csv",
            filetypes=[("CSV","*.csv")],initialfile="statystyki.csv" if summary else "proby.csv")
        if path:
            try:
                export(path,self.results,summary)
            except OSError as exc:
                messagebox.showerror("Eksport",str(exc),parent=self)

    def close(self):
        self.token.set()
        if self.pending is not None:
            self.after_cancel(self.pending)
        self.destroy()
