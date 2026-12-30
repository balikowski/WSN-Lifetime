"""Edycja współrzędnych w tym samym formacie co plik wejściowy."""
import tkinter as tk
from tkinter import ttk, messagebox
from tkinter.scrolledtext import ScrolledText

from simulation.scenario import geometry_text, geometry, read_sections
from .theme import FONT, INK, LINE


class Positions(tk.Toplevel):
    def __init__(self, app):
        super().__init__(app)
        self.title("Rozmieszczenie czujników i punktów")
        self.transient(app)
        self.app = app
        net = app.sim.network
        self.grid_spec = g = net.grid
        body = ttk.Frame(self,padding=18)
        body.pack(fill="both",expand=True)
        ttk.Label(body,text=f"Obszar {g.width:g} × {g.height:g} m",font=(FONT,-18,"bold")).pack(anchor="w")
        ttk.Label(body,text="Początek układu jest w lewym górnym rogu. Dodaj, zmień lub usuń wiersze.",
                  style="Quiet.TLabel").pack(anchor="w",pady=(4,14))
        panels = ttk.Frame(body)
        panels.pack(fill="both",expand=True,pady=16)

        def column(title, hint, value):
            box = ttk.Frame(panels)
            box.pack(side="left",fill="both",expand=True,padx=4)
            ttk.Label(box,text=title,font=(FONT,-15,"bold")).pack(anchor="w")
            ttk.Label(box,text=hint,style="Quiet.TLabel").pack(anchor="w",pady=(4,8))
            text = ScrolledText(box,width=38,height=14,wrap="none",font=("Consolas",-14),
                                relief="flat",highlightthickness=1,highlightbackground=LINE,
                                foreground=INK,padx=8,pady=8,undo=True)
            text.insert("1.0",value)
            text.pack(fill="both",expand=True)
            return text

        sensors,pois = geometry_text(net)
        self.sensors = column("Czujniki","S1 = x y promień [energia]",sensors)
        self.pois = column("Punkty POI","P1 = x y",pois)
        ttk.Label(body,text="Pomiń energię, by użyć wartości z zakładki Symulacja. Pusta lista POI oznacza pomiar powierzchni.",
                  style="Quiet.TLabel").pack(anchor="w",pady=(0,12))
        ttk.Button(body,text="Zastosuj i resetuj",style="Run.TButton",command=self.apply).pack(side="right")
        ttk.Button(body,text="Anuluj",command=self.destroy).pack(side="right",padx=8)
        self.grab_set()

    def apply(self):
        try:
            sections = read_sections("[czujniki]\n"+self.sensors.get("1.0","end")+
                                     "[poi]\n"+self.pois.get("1.0","end"))
            net = geometry(self.grid_spec,sections)
        except ValueError as exc:
            messagebox.showerror("Niepoprawne rozmieszczenie",str(exc),parent=self)
            return
        if self.app.configure_run(False,net):
            self.app.set_geometry_fields(net, None)
            self.destroy()
