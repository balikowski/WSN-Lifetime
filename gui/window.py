from threading import Thread, Event
from queue import Queue, Empty
from optimization.registry import METHODS, Options, optimize
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from datetime import datetime
from pathlib import Path
from dataclasses import replace
from time import perf_counter
from experiments.single_export import save_run
from core.generator import generate
from core.network import Grid
from simulation.scenario import load_scenario, serialize
from .positions import Positions
from simulation.simulator import Simulator, Config, DEAD
from .map_view import draw, BG
from .experiments import Experiments
from .parameters import FIELDS, label, read_options

from .theme import INK, ACCENT, FONT, MUTED, install
from core.diagnostics import diagnose


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Czas życia sieci sensorowej")
        self.geometry(f"1140x{min(810,max(635,self.winfo_screenheight()-105))}")
        self.configure(bg="#edf2f6")
        self.job = None
        self.cancel = None
        self.plan = None
        self.method = "Ręcznie"
        self.protocol("WM_DELETE_WINDOW", self.close)
        self.sim = None
        self.points = {}
        self.fields = {}
        self.columnconfigure(1, weight=1)
        self.rowconfigure(0, weight=1)
        install(self)
        sidebar = ttk.Frame(self,padding=(18,18))
        sidebar.grid(row=0,column=0,sticky="nsew")
        ttk.Label(sidebar,text="Ustawienia",font=(FONT,-19,"bold")).pack(anchor="w",pady=(0,16))
        tabs = ttk.Notebook(sidebar)
        tabs.pack(fill="both",expand=True)

        def tab(name):
            panel = ttk.Frame(tabs,padding=(2,12))
            tabs.add(panel,text=name)
            return panel

        def field(parent,key,text,value):
            ttk.Label(parent,text=text,style="Quiet.TLabel").pack(anchor="w",pady=(5,2))
            self.fields[key] = tk.StringVar(value=value)
            ttk.Entry(parent,textvariable=self.fields[key],width=23).pack(fill="x")

        net = tab("Sieć")
        for args in [("cols","Kolumny","20"),("rows","Wiersze","20"),
                     ("step","Bok pola (m)","5"),("count","Liczba czujników","15"),
                     ("radius","Promień pomiaru (m)","42"),("seed","Ziarno losowania","42")]:
            field(net,*args)
        ttk.Button(net,text="Generuj sieć",style="Run.TButton",command=self.generate).pack(fill="x",pady=14)
        ttk.Label(net,text="Puste ziarno losuje nowy układ przy każdym generowaniu.",style="Quiet.TLabel",wraplength=260).pack(anchor="w")
        ttk.Button(net,text="Zmień tylko promień",command=self.radius_only).pack(fill="x",pady=(14,0))
        params = tab("Symulacja")
        for args in [("threshold","Wymagane pokrycie (%)","90"),("energy","Energia początkowa","100"),
                     ("cost","Koszt pracy na rundę","1"),("sleep","Koszt snu na rundę","0,1"),
                     ("delay","Odstęp między rundami (ms)","500")]:
            field(params,*args)
        ttk.Button(params,text="Zastosuj i resetuj",style="Run.TButton",command=self.reset).pack(fill="x",pady=14)
        ttk.Label(params,text="Reset zachowuje położenie czujników, przywraca energię i usuwa historię.",wraplength=220).pack(anchor="w")
        panel = tab("Algorytm")
        self.choice = ttk.Combobox(panel, state="readonly", values=["Ręcznie", *METHODS], width=26)
        self.choice.current(0)
        self.choice.pack(fill="x")
        self.choice.bind("<<ComboboxSelected>>", self.change_method)
        defaults = Options()
        self.settings = {
            method: {key: tk.StringVar(value=str(getattr(defaults,key))) for key in keys}
            for method, keys in FIELDS.items()
        }
        self.parameter_panel = ttk.Frame(panel)
        self.parameter_panel.pack(fill="x",pady=8)
        self.show_parameters()
        history = tab("Historia")
        self.table = ttk.Treeview(history,columns=("r","p","n","e"),show="headings",height=12)
        for k,title,width in [("r","Runda",56),("p","Pok. %",66),("n","Akt.",42),("e","Energia",78)]:
            self.table.heading(k,text=title)
            self.table.column(k,width=width,anchor="center")
        scroll = ttk.Scrollbar(history,command=self.table.yview)
        self.table.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right",fill="y")
        self.table.pack(fill="both",expand=True)
        view = ttk.Frame(self,padding=16)
        view.grid(row=0,column=1,sticky="nsew",padx=(1,0))
        header = ttk.Frame(view)
        header.pack(fill="x")
        for title, command in [("Wczytaj TXT",self.load_file),("Zapisz TXT",self.save_file),
                               ("Rozmieszczenie",self.edit_positions)]:
            ttk.Button(header,text=title,command=command).pack(side="left",padx=(0,6))
        ttk.Button(header,text="Eksperymenty",command=self.experiments).pack(side="right")
        self.export_button = ttk.Button(header,text="Eksportuj CSV",command=self.export_run)
        self.export_button.pack(side="right",padx=(0,8))
        self.info = ttk.Label(view,style="Quiet.TLabel",wraplength=580)
        self.info.pack(anchor="w",pady=(3,14))
        stats = ttk.Frame(view)
        stats.pack(fill="x")
        self.metrics = []
        for i,name in enumerate(("Runda","Pokrycie","Próg","Aktywne","Energia")):
            stats.columnconfigure(i,weight=1,uniform="stats")
            ttk.Label(stats,text=name,style="Quiet.TLabel").grid(row=0,column=i,sticky="w")
            value = ttk.Label(stats,style="Value.TLabel")
            value.grid(row=1,column=i,sticky="w")
            self.metrics.append(value)
        self.diagnostic = ttk.Label(view,style="Quiet.TLabel",wraplength=575)
        self.diagnostic.pack(anchor="w",pady=(9,0))
        buttons = ttk.Frame(view)
        buttons.pack(side="bottom",fill="x",pady=(10,0))
        for name,cmd in [("Start",self.start),("Pauza",self.pause),("Następna runda",self.single),("Reset",self.reset)]:
            ttk.Button(buttons,text=name,command=cmd,style="Run.TButton" if name=="Start" else "TButton").pack(side="left",padx=(0,6))
        tools = ttk.Frame(view)
        tools.pack(side="bottom",fill="x")
        self.ranges = tk.BooleanVar(value=True)
        self.labels = tk.BooleanVar(value=True)
        for text,flag in [("Zasięgi",self.ranges),("Identyfikatory",self.labels)]:
            ttk.Checkbutton(tools,text=text,variable=flag,command=self.redraw).pack(side="left",padx=(0,12))
        self.detail = ttk.Label(view,style="Quiet.TLabel",wraplength=600,text="Kliknij czujnik, aby go uśpić lub obudzić.")
        self.detail.pack(side="bottom",anchor="w",pady=6)
        legend = ttk.Frame(view)
        legend.pack(side="bottom",anchor="w")
        for text,color in [("● Aktywny","#174d66"),("◎ Krytyczny","#b73e32"),("● Uśpiony","#a26000"),("● Rozładowany","#66737e")]:
            ttk.Label(legend,text=text,foreground=color).pack(side="left",padx=(0,16))
        self.canvas = tk.Canvas(view,background=BG,width=370,height=260,highlightthickness=0)
        self.canvas.pack(fill="both",expand=True)
        self.canvas.bind("<Configure>",self.redraw)
        self.canvas.bind("<Button-1>",self.toggle)
        self.canvas.bind("<Motion>",self.hover)
        self.canvas.bind("<Leave>",self.leave)
        self.focus_id = None
        self.generate()
        tabs.select(net)
        self.update_idletasks()
        self.minsize(max(880,self.winfo_reqwidth()),max(610,self.winfo_reqheight()))

    def edit_positions(self):
        self.pause()
        Positions(self)

    def set_geometry_fields(self,net,seed):
        self.network_seed = seed
        values = dict(cols=net.grid.columns,rows=net.grid.rows,step=net.grid.step,
                      count=len(net.sensors),seed="" if seed is None else seed,
                      radius=net.sensors[0].radius if net.sensors else 42)
        for key,value in values.items():
            self.fields[key].set(str(value))

    def load_file(self):
        self.pause()
        path = filedialog.askopenfilename(parent=self,title="Wczytaj konfigurację sieci",
                                          filetypes=[("Pliki tekstowe","*.txt"),("Wszystkie","*.*")])
        if not path:
            return
        try:
            net,cfg = load_scenario(path)
        except (ValueError,OSError) as exc:
            messagebox.showerror("Nie udało się wczytać sieci",str(exc),parent=self)
            return
        self.set_geometry_fields(net,None)
        for key,value in dict(energy=cfg.energy,cost=cfg.active_cost,sleep=cfg.sleep_cost,
                              threshold=cfg.threshold,delay=self.delay).items():
            self.fields[key].set(str(value))
        self.start_run(net,cfg)

    def save_file(self):
        self.pause()
        path = filedialog.asksaveasfilename(parent=self,title="Zapisz zatwierdzone ustawienia sieci",
                                            defaultextension=".txt",filetypes=[("Pliki tekstowe","*.txt")])
        if path:
            try:
                Path(path).write_text(serialize(self.sim.network,self.sim.config),encoding="utf-8")
            except OSError as exc:
                messagebox.showerror("Nie udało się zapisać sieci",str(exc),parent=self)

    def export_run(self):
        if self.cancel is not None or not (self.sim.history or self.sim.reason):
            return
        self.pause()
        filename = self.method.replace(" ","_")
        filename = f"{filename}_{datetime.now():%Y%m%d_%H%M%S}.csv"
        path = filedialog.asksaveasfilename(parent=self,initialfile=filename,
            title="Zapisz przebieg symulacji",defaultextension=".csv",filetypes=[("CSV","*.csv")])
        if not path:
            return
        params = {k:getattr(self.options,k) for k in FIELDS[self.method]}
        try:
            save_run(path,self.sim,self.method,params,self.network_seed,self.elapsed,
                     len(self.plan) if self.plan is not None else None,self.selections)
        except (ValueError,OSError) as exc:
            messagebox.showerror("Nie udało się zapisać CSV",str(exc),parent=self)

    def experiments(self):
        self.pause()
        Experiments(self)

    def leave(self,event):
        self.focus_id = None
        self.describe()

    def radius_only(self):
        if self.sim.network.sensors:
            old = self.sim.network
            try:
                radius = float(self.fields["radius"].get().replace(",","."))
                if not 0 < radius <= 100000:
                    raise ValueError
            except ValueError:
                messagebox.showerror("Promień","Podaj promień większy od 0 do 100 000 m.",parent=self)
                return
            net = replace(old,sensors=tuple(replace(s,radius=radius) for s in old.sensors))
            self.configure_run(False,net)
        else:
            messagebox.showinfo("Brak czujników","Wygeneruj sieć z czujnikami.",parent=self)

    def generate(self):
        self.configure_run(True)

    def reset(self):
        self.configure_run(False)

    def configure_run(self,new,override=None):
        self.pause()
        v = {k:x.get().strip().replace(",",".") for k,x in self.fields.items()}
        try:
            method = self.choice.get()
            options = read_options(method, self.settings[method])
            delay = int(v["delay"])
            if not 10 <= delay <= 60000:
                raise ValueError("Odstęp musi wynosić od 10 do 60 000 ms.")
            cfg = Config(*(float(v[k]) for k in ("energy","cost","sleep","threshold")))
            if new:
                grid = Grid(int(v["cols"]),int(v["rows"]),float(v["step"]))
                net = generate(grid,int(v["count"]),float(v["radius"]),int(v["seed"]) if v["seed"] else None)
                if self.sim:
                    net = replace(net,pois=self.sim.network.pois)
            else:
                net = override or self.sim.network
        except ValueError as exc:
            msg = str(exc)
            if msg.startswith(("invalid literal","could not convert")):
                msg = "Sprawdź liczby. Liczebności, ziarno i odstęp muszą być całkowite."
            if self.choice.get() != self.method:
                self.choice.set(self.method)
                self.show_parameters()
            messagebox.showerror("Niepoprawne parametry",msg,parent=self)
            return
        self.method = self.choice.get()
        self.options = options
        self.delay = delay
        if new:
            self.network_seed = int(v["seed"]) if v["seed"] else None
        self.start_run(net,cfg)
        return True

    def start_run(self,net,cfg):
        self.plan = None
        self.selections = []
        self.elapsed = None
        self.sim = Simulator(net,cfg)
        self.report = diagnose(self.sim)
        mode = f"◆ POI ({len(net.pois)}), zielone pokryte, czerwone odkryte" if net.pois else "Powierzchnia"
        self.diagnostic.configure(text=mode+"   •   "+self.report.summary(),
                                  foreground="#a33a2e" if self.report.ceiling is not None else MUTED)
        self.focus_id = None
        for item in self.table.get_children():
            self.table.delete(item)
        self.refresh()

    def redraw(self,event=None):
        if self.sim:
            self.points = draw(self.canvas,self.sim.network,self.ranges.get(),self.labels.get(),
                               self.sim,self.report.critical) or {}

    def hit(self,event):
        distance,name = min((((x-event.x)**2+(y-event.y)**2,k)
                            for k,(x,y) in self.points.items()),default=(1000,None))
        return name if distance <= 81 else None

    def hover(self,event):
        name = self.hit(event)
        if name != self.focus_id:
            self.focus_id = name
            self.describe()

    def describe(self):
        k = self.focus_id
        text = "Kliknij czujnik, aby go uśpić lub obudzić."
        if self.method != "Ręcznie":
            text = "Najedź na czujnik, aby sprawdzić jego stan."
        if k:
            state = {"ACTIVE":"aktywny","SLEEP":"uśpiony","DEAD":"rozładowany"}[self.sim.state(k)]
            text = f"{k}   •   {state}   •   Energia {self.sim.energy[k]} / {self.sim.initial[k]}"
        if k in self.report.critical:
            text += "   •   Pokrycie bez niego przy pozostałych aktywnych: "+f"{self.report.critical[k]:.2f}%".replace(".",",")
        self.detail.config(text=text)

    def toggle(self,event):
        k = self.hit(event)
        if self.method == "Ręcznie" and k and not self.sim.reason and self.sim.state(k) != DEAD:
            self.pause()
            self.focus_id = k
            self.sim.select(self.sim.active ^ {k})
            self.refresh()

    def refresh(self):
        s = self.sim
        enabled = (s.history or s.reason) and self.cancel is None
        self.export_button.configure(state="normal" if enabled else "disabled")
        values = [str(len(s.history)),f"{s.coverage:.2f}%",f"{s.config.threshold:g}%",
                  f"{len(s.active)}/{len(s.energy)}",f"{s.remaining:.1f}"]
        for widget,value in zip(self.metrics,values):
            widget.configure(text=value.replace(".",","))
        self.metrics[1].configure(foreground=ACCENT if s.coverage>=s.config.threshold else "#b43a28")
        msg = "Symulacja trwa" if self.job is not None else "Przed startem"
        if self.job is None and s.history:
            msg = "Pauza"
        if s.coverage < s.config.threshold:
            msg = "Poniżej progu. Obudź czujniki przed kolejną rundą."
        if s.reason:
            msg = f"Koniec po {len(s.history)} rundach. {s.reason}"
        if self.cancel is not None:
            msg = "Obliczanie harmonogramu…"
        elif self.plan is not None and not s.reason:
            msg += f"  •  Plan na {len(self.plan)} rund"
        self.info.config(text=self.method+"    /    "+msg,foreground="#b43a28" if s.reason or s.coverage<s.config.threshold else ACCENT)
        self.describe()
        self.redraw()

    def close(self):
        if self.cancel:
            self.cancel.set()
        self.destroy()

    def show_parameters(self):
        panel = self.parameter_panel
        for widget in panel.winfo_children():
            widget.destroy()
        method = self.choice.get()
        for key in FIELDS[method]:
            line = ttk.Frame(panel)
            line.pack(fill="x", pady=4)
            ttk.Label(line, text=label(method,key)).pack(side="left")
            ttk.Entry(line, textvariable=self.settings[method][key], width=8).pack(side="right")
        if FIELDS[method]:
            ttk.Button(panel,text="Zastosuj i resetuj",command=self.reset).pack(fill="x",pady=10)
            hint = "Start oblicza i odtwarza plan. Pauza przerywa obliczenia lub wstrzymuje odtwarzanie."
        else:
            hint = "Klikaj czujniki na mapie, aby je usypiać lub wybudzać."
        ttk.Label(panel,text=hint,wraplength=230).pack(anchor="w")

    def change_method(self,event):
        method = self.choice.get()
        read_options(method, self.settings[method], repair=True)
        self.show_parameters()
        self.reset()

    def pause(self):
        if self.cancel is not None:
            self.cancel.set()
            self.cancel = None
        if self.job is not None:
            self.after_cancel(self.job)
            self.job = None
        if self.sim:
            self.refresh()

    def start(self):
        if self.job is None:
            self.request(True)

    def single(self):
        self.pause()
        self.request(False)

    def request(self,repeat):
        if self.sim.reason:
            return
        if self.method == "Ręcznie" or self.plan is not None:
            self.tick(repeat)
            return
        # Tylko główny wątek dotyka Tk. Reset odłącza kolejkę starego planu.
        output = Queue()
        token = self.cancel = Event()
        args = (self.method,self.sim.network,self.sim.config,self.options,token)

        def work():
            try:
                start = perf_counter()
                result = optimize(*args)
                output.put((*result,perf_counter()-start))
            except Exception as exc:
                output.put(exc)

        def poll():
            if token is not self.cancel:
                return
            try:
                result = output.get_nowait()
            except Empty:
                self.job = self.after(50,poll)
                return
            self.job = self.cancel = None
            if isinstance(result,Exception):
                self.refresh()
                messagebox.showerror("Błąd algorytmu",str(result),parent=self)
                return
            self.problem,self.plan,self.elapsed = result
            self.tick(repeat)

        Thread(target=work,daemon=True).start()
        self.job = self.after(50,poll)
        self.refresh()

    def tick(self,repeat):
        self.job = None
        s = self.sim
        if self.plan is not None:
            s.select(self.problem.decode(self.plan[len(s.history)]))
        ids = " ".join(k for k in s.energy if k in s.active)
        if s.step():
            self.selections.append(ids)
            r = s.history[-1]
            item = self.table.insert("", "end", values=(r.number,f"{r.coverage:.2f}",r.active_count,f"{r.remaining:.2f}"))
            self.table.see(item)
        if self.plan is not None and not s.reason and len(s.history) == len(self.plan):
            s.reason = "Osiągnięto limit rund. Sieć może działać dłużej."
        if repeat and not s.reason:
            self.job = self.after(self.delay,self.tick,True)
        self.refresh()
