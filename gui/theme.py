from tkinter import ttk

INK = "#172b36"
ACCENT = "#006c61"
MUTED = "#536773"
LINE = "#d9e1e4"
PAPER = "#f4f7f8"
FONT = "Segoe UI"


def install(root):
    style = ttk.Style(root)
    style.theme_use("clam")
    style.configure(".", font=(FONT,-14), background="white", foreground=INK,
                    bordercolor=LINE, lightcolor="white", darkcolor="white")
    style.configure("TLabel",padding=0)
    style.configure("Quiet.TLabel",foreground=MUTED,font=(FONT,-13))
    style.configure("Value.TLabel",font=(FONT,-21,"bold"))
    for name in ("TEntry","TCombobox"):
        style.configure(name,padding=6,fieldbackground=PAPER,lightcolor=PAPER,darkcolor=PAPER)
        style.map(name,bordercolor=[("focus",ACCENT)],fieldbackground=[("readonly",PAPER)])
    for name,bg,fg,hover in [("TButton",PAPER,INK,"#e3eaed"),
                             ("Run.TButton",ACCENT,"white","#00534b"),
                             ("TMenubutton",INK,"white","#264553")]:
        style.configure(name,padding=(13,8),relief="flat",anchor="center",background=bg,
                        foreground=fg,bordercolor=bg,lightcolor=bg,darkcolor=bg)
        style.map(name,background=[("active",hover)],foreground=[("disabled","#91a1ac")],
                  bordercolor=[("focus",ACCENT)])
    style.configure("TNotebook",background="white",borderwidth=0,tabmargins=0)
    style.configure("TNotebook.Tab",font=(FONT,-13),padding=(10,9),borderwidth=0)
    style.map("TNotebook.Tab",background=[("selected","#dff1ed"),("!selected",PAPER)],
              foreground=[("selected",ACCENT),("!selected",MUTED)])
    style.configure("TCheckbutton",padding=(0,3))
    style.map("TCheckbutton",background=[("active","white")],
              indicatorbackground=[("selected",ACCENT),("!selected","white")],
              indicatorforeground=[("selected","white")])
    style.configure("Treeview",rowheight=31,fieldbackground="white",font=(FONT,-13))
    style.configure("Treeview.Heading",padding=6,background=PAPER,font=(FONT,-13,"bold"))
    style.map("Treeview",background=[("selected","#dff1ed")],foreground=[("selected",INK)])
    style.configure("Horizontal.TProgressbar",background=ACCENT,troughcolor=PAPER)
