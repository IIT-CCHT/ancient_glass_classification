#!/usr/bin/env python3
"""
Ancient Glass Geochemical Analysis — Windows GUI  v0.1
=======================================================
• Drag-and-drop a CSV or XLSX file onto the window.
• LEFT-click a dot  → select row in Classification & Raw Data tables.
• RIGHT-click a dot → exclude sample (dot disappears, tables row grays out,
                      plots are redrawn without it).
• RIGHT-click a table row → exclude sample (or reactivate if already excluded).
• Ctrl+click / Shift+click rows → multi-select; right-click excludes all selected.

Install deps once:
    pip install matplotlib numpy tkinterdnd2
"""

import os, sys, csv, zipfile, warnings
import xml.etree.ElementTree as ET
import numpy as np

warnings.filterwarnings("ignore")

import matplotlib
matplotlib.use("TkAgg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk

try:
    from tkinterdnd2 import DND_FILES, TkinterDnD as _TkDnD
    _BASE = _TkDnD.Tk
    HAS_DND = True
except ImportError:
    import tkinter as _tk
    _BASE = _tk.Tk
    HAS_DND = False

import tkinter as tk
from tkinter import ttk, filedialog, messagebox

# ═════════════════════════════════════════════════════════════════════════════
#  ANALYSIS CORE
# ═════════════════════════════════════════════════════════════════════════════

GLASS_COLORS = {
    "Egypt":     "#E6B800",
    "Palestine": "#2196F3",
    "Secondary": "#E53935",
    "Unknown":   "#9E9E9E",
}
SAND_COLORS = {
    "Mediterranean coastal": "#00BCD4",
    "Inland sand":           "#8BC34A",
    "Syro-Palestinian":      "#3F51B5",
    "Egypt sand":            "#FF5722",
    "Alexandria":            "#9C27B0",
    "Apulia/Basilicata":     "#009688",
    "Unknown":               "#9E9E9E",
}
OXIDE_TO_ELEM = {
    "SiO2":"Si","Na2O":"Na","Al2O3":"Al","K2O":"K","CaO":"Ca",
    "MgO":"Mg","Fe2O3":"Fe","FeO":"Fe","TiO2":"Ti","P2O5":"P",
    "MnO":"Mn","Cr2O3":"Cr",
}

ELEM_TO_OXIDE = {
    "Na": "Na2O",
    "K":  "K2O",
    "Mg": "MgO",
    "Ca": "CaO",
    "Al": "Al2O3",
    "Si": "SiO2",
    "Fe": "Fe2O3",
    "Mn": "MnO",
    "Ti": "TiO2",
    "P":  "P2O5",
}

# ── loaders ───────────────────────────────────────────────────────────────────

def _xlsx_rows(path):
    with zipfile.ZipFile(path) as z:
        NS = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
        shared = []
        with z.open("xl/sharedStrings.xml") as f:
            root = ET.parse(f).getroot()
            for si in root.findall(f"{{{NS}}}si"):
                shared.append("".join(t.text or "" for t in si.findall(f".//{{{NS}}}t")))
        rows = []
        with z.open("xl/worksheets/sheet1.xml") as f:
            root = ET.parse(f).getroot()
            for row in root.findall(f".//{{{NS}}}row"):
                rd = []
                for c in row.findall(f"{{{NS}}}c"):
                    t = c.get("t",""); v = c.find(f"{{{NS}}}v")
                    rd.append(shared[int(v.text)] if (v is not None and v.text and t=="s")
                              else (v.text if (v is not None and v.text) else ""))
                rows.append(rd)
    return rows

def load_data(path):
    ext = os.path.splitext(path)[1].lower()
    if ext == ".csv":
        with open(path, newline="", encoding="utf-8-sig") as f:
            rows = list(csv.reader(f))
    elif ext in (".xlsx", ".xls"):
        try:
            import pandas as pd
            try:
                df = pd.read_excel(path, sheet_name="LA-ICP-MS_Finale").fillna("")
            except Exception:
                df = pd.read_excel(path).fillna("")
            rows = [list(df.columns)] + [[str(v) for v in r] for r in df.values.tolist()]
        except ImportError:
            rows = _xlsx_rows(path)
    else:
        raise ValueError(f"Unsupported format: {ext}")
    if not rows:
        raise ValueError("Empty file")
    headers = rows[0]; ncols = len(headers)
    raw = {h: [] for h in headers}
    for row in rows[1:]:
        row = row + [""] * (ncols - len(row))
        for h, v in zip(headers, row):
            raw[h].append(v)
    data = {}
    for h, vals in raw.items():
        if h == "Sample":
            data[h] = vals
        else:
            arr = []
            for v in vals:
                try:
                    fv = float(v) if v not in ("", None) else np.nan
                    arr.append(max(0.0, fv) if not np.isnan(fv) else np.nan)  # negatives → 0
                except:
                    arr.append(np.nan)
            data[h] = np.array(arr, dtype=float)
    return data, len(rows) - 1


def load_conv_factors(path):
    """Load oxide→element conversion factors from 'Fattori di conversione' sheet.
    Returns {oxide_name: (element_symbol, factor)} where
    element_ppm = (oxide_wt% / factor) * 10000.
    Falls back to {} if sheet is absent or file is not xlsx.
    """
    if os.path.splitext(path)[1].lower() not in ('.xlsx', '.xls'):
        return {}
    try:
        import pandas as pd
        df = pd.read_excel(path, sheet_name="Fattori di conversione",
                           header=0, usecols=[0, 1, 2])
        factors = {}
        for _, row in df.iterrows():
            elem   = str(row.iloc[0]).strip()
            oxide  = str(row.iloc[1]).strip()
            try:
                factor = float(str(row.iloc[2]).replace(',', '.'))
            except (ValueError, TypeError):
                continue
            if elem in ('nan', '') or oxide in ('nan', '') or factor <= 0:
                continue
            factors[oxide] = (elem, factor)
        return factors
    except Exception:
        return {}

def gcol(data, name, n):
    if name in data and isinstance(data[name], np.ndarray):
        return np.nan_to_num(data[name].copy(), nan=0.0)
    alias = OXIDE_TO_ELEM.get(name)
    if alias and alias in data and isinstance(data[alias], np.ndarray):
        return np.nan_to_num(data[alias].copy(), nan=0.0)
    return np.zeros(n)

def gppm(data, elem, n):
    return gcol(data, elem, n) * 10_000

def classify_glass(data, n):
    MnO = gcol(data,"MnO",n); Sb = gppm(data,"Sb",n)
    Cu  = gcol(data,"Cu",n);  Pb = gcol(data,"Pb",n); Co = gcol(data,"Co",n)
    low = (Cu<0.01)&(Pb<0.01)&(Co<0.01)
    lbl = np.full(n,"Unknown",dtype=object)
    lbl[(MnO>0.1)&(Sb>30)]       = "Secondary"
    lbl[(MnO<0.1)&(Sb>30)&low]   = "Egypt"
    lbl[(MnO>0.1)&(Sb<30)&low]   = "Palestine"
    return lbl

def classify_sand(data, n):
    Al = gcol(data,"Al2O3",n); Ti = gcol(data,"TiO2",n)
    Zr = gppm(data,"Zr",n);    Sr = gppm(data,"Sr",n)
    syro  = (Al>2)  &(Ti<0.10)&(Zr<80)
    egypt = (Al>2)  &(Ti>0.25)&(Zr>190)
    alex  = (Al<0.3)&(Ti<0.30)&(Zr<20)
    apul  = (Al<2)  &(Ti<0.10)&(Zr<80)&~syro&~alex
    coast = (Sr>250)&(Zr<110) &~syro&~egypt&~alex&~apul
    inland= (Sr<250)&(Zr>110) &~syro&~egypt&~alex&~apul
    lbl = np.full(n,"Unknown",dtype=object)
    lbl[coast]="Mediterranean coastal"; lbl[inland]="Inland sand"
    lbl[apul] ="Apulia/Basilicata";     lbl[alex]  ="Alexandria"
    lbl[syro] ="Syro-Palestinian";      lbl[egypt] ="Egypt sand"
    return lbl

# ═════════════════════════════════════════════════════════════════════════════
#  PLOT HELPERS
#  active: boolean array (len=n). False = excluded, point is not drawn.
# ═════════════════════════════════════════════════════════════════════════════

def _handles(labels, cmap):
    seen = {}
    for lb in labels:
        if lb not in seen:
            seen[lb] = mpatches.Patch(color=cmap.get(lb,"#777"), label=lb)
    return list(seen.values())

def scatter(ax, x, y, labels, cmap, xlabel, ylabel, title, active=None,
            x_col=None, y_col=None, x_orig=None, y_orig=None):
    """Plot scatter; only active==True points are drawn and pickable.
    x_col/y_col: column names used for in-place unit updates.
    x_orig/y_orig: unscaled wt% arrays; stored on artists for rescaling.
    """
    if active is None:
        active = np.ones(len(x), dtype=bool)

    for lb in np.unique(labels):
        m = (labels == lb) & active
        orig = np.where(m)[0]
        xm, ym = x[m], y[m]
        valid = np.isfinite(xm) & np.isfinite(ym)
        if not valid.any():
            continue
        sc = ax.scatter(xm[valid], ym[valid],
                        c=cmap.get(lb,"#777"), edgecolors="k",
                        linewidths=0.35, s=50, alpha=0.88,
                        label=lb, picker=6, zorder=3)
        sc._sample_indices = orig[valid]
        sc._x_col  = x_col
        sc._y_col  = y_col
        xo = x_orig[m][valid] if x_orig is not None else xm[valid]
        yo = y_orig[m][valid] if y_orig is not None else ym[valid]
        sc._x_orig = xo.copy()
        sc._y_orig = yo.copy()

    ax._x_col        = x_col
    ax._y_col        = y_col
    ax._xlabel_base  = xlabel
    ax._ylabel_base  = ylabel
    ax.set_xlabel(xlabel, fontsize=8)
    ax.set_ylabel(ylabel, fontsize=8)
    ax.set_title(title, fontsize=9, fontweight="bold")
    ax.grid(True, ls="--", alpha=0.35, lw=0.5)
    ax.legend(handles=_handles(labels[active], cmap), fontsize=7,
              markerscale=0.85, framealpha=0.7)

# ── ternary ───────────────────────────────────────────────────────────────────

def _t2c(a, b, c):
    tot = a + b + c
    with np.errstate(invalid="ignore", divide="ignore"):
        x = np.where(tot>0, (2*b+c)/(2*tot), np.nan)
        y = np.where(tot>0, np.sqrt(3)/2*c/tot, np.nan)
    return x, y

def _t2cs(a, b, c):
    x, y = _t2c(np.array([a]), np.array([b]), np.array([c]))
    return float(x[0]), float(y[0])

def _draw_ternary_frame(ax, la, lb, lc):
    H = np.sqrt(3)/2
    ax.set_aspect("equal"); ax.axis("off")
    ax.add_patch(plt.Polygon([[0,0],[1,0],[.5,H]],
                 fill=False, edgecolor="black", lw=1.3, zorder=5))
    for t in (20, 40, 60, 80):
        r = 100 - t
        for a0,b0,c0,a1,b1,c1 in [
            (t,r,0,t,0,r),(r,t,0,0,t,r),(r,0,t,0,r,t)]:
            x0,y0 = _t2cs(a0,b0,c0); x1,y1 = _t2cs(a1,b1,c1)
            ax.plot([x0,x1],[y0,y1], color="#ccc", lw=0.5, zorder=1)
        for a0,b0,c0,dx,dy,ha,va in [
            (t,0,r,-.03, 0,"right","center"),
            (r,t,0,  0,-.04,"center","top"),
            (0,r,t, .03, 0,"left","center")]:
            x0,y0 = _t2cs(a0,b0,c0)
            ax.text(x0+dx, y0+dy, str(t), ha=ha, va=va, fontsize=6, color="gray")
    ax.text(-.07,-.06,la, ha="center",va="top",   fontsize=8,fontweight="bold")
    ax.text(1.07,-.06,lb, ha="center",va="top",   fontsize=8,fontweight="bold")
    ax.text(.50,H+.07,lc, ha="center",va="bottom",fontsize=8,fontweight="bold")
    ax.set_xlim(-.22,1.22); ax.set_ylim(-.18,H+.22)

def ternary_scatter(ax, a, b, c, labels, cmap, la, lb, lc, title, active=None):
    if active is None:
        active = np.ones(len(a), dtype=bool)
    _draw_ternary_frame(ax, la, lb, lc)
    ax.set_title(title, fontsize=9, fontweight="bold", pad=20)
    tot = a + b + c
    with np.errstate(invalid="ignore"):
        an = np.where(tot>0, a/tot*100, np.nan)
        bn = np.where(tot>0, b/tot*100, np.nan)
        cn = np.where(tot>0, c/tot*100, np.nan)
    for lb_ in np.unique(labels):
        m = (labels == lb_) & active
        orig = np.where(m)[0]
        am, bm, cm = an[m], bn[m], cn[m]
        v = np.isfinite(am) & np.isfinite(bm) & np.isfinite(cm)
        if not v.any(): continue
        xc, yc = _t2c(am[v], bm[v], cm[v])
        sc = ax.scatter(xc, yc,
                        c=cmap.get(lb_,"#777"), edgecolors="k",
                        linewidths=0.35, s=50, alpha=0.88,
                        zorder=3, picker=6)
        sc._sample_indices = orig[v]
    ax.legend(handles=_handles(labels[active], cmap), fontsize=7,
              loc="lower right", bbox_to_anchor=(1.08,-.04), framealpha=0.7)

# ── figure builders ───────────────────────────────────────────────────────────

def make_flux_figure(data, n, gl, active=None, col_units=None, conv_factors=None):
    if active is None:
        active = np.ones(n, dtype=bool)
    if col_units is None:
        col_units = {}
    if conv_factors is None:
        conv_factors = {}
    def _title(x_col, y_col, base_x, base_y):
        x = _lbl(x_col, base_x) if x_col else base_x
        y = _lbl(y_col, base_y) if y_col else base_y
        return f"{x} vs {y}"
    def _f(name):
        if not col_units.get(name): return 1.0
        return (10000.0 / conv_factors[name][1]) if name in conv_factors else 1e4
    def _lbl(col, pretty):
        if col_units.get(col):
            return f"{conv_factors[col][0]} (ppm)" if col in conv_factors else f"{pretty} (ppm)"
        return f"{pretty} (wt%)"
    Na2O_r = gcol(data,"Na2O",n); K2O_r  = gcol(data,"K2O",n)
    MgO_r  = gcol(data,"MgO",n);  CaO_r  = gcol(data,"CaO",n)
    P2O5_r = gcol(data,"P2O5",n)
    Na2O = Na2O_r*_f("Na2O"); K2O  = K2O_r*_f("K2O")
    MgO  = MgO_r *_f("MgO");  CaO  = CaO_r*_f("CaO")
    P2O5 = P2O5_r*_f("P2O5")
    fig, axes = plt.subplots(2, 3, figsize=(15,9), facecolor="#f8f8f8")
    fig.suptitle("Flux Plots — Glass Provenance", fontsize=12, fontweight="bold")
    cm = GLASS_COLORS
    scatter(axes[0,0],MgO, K2O,      gl,cm,_lbl("MgO","MgO"),_lbl("K2O","K₂O"),_title("MgO", "K2O", "MgO", "K₂O"),active,
            x_col="MgO",  y_col="K2O",  x_orig=MgO_r,  y_orig=K2O_r)
    scatter(axes[0,1],Na2O,K2O,      gl,cm,_lbl("Na2O","Na₂O"),_lbl("K2O","K₂O"),_title("Na2O", "K2O", "Na₂O", "K₂O"),active,
            x_col="Na2O", y_col="K2O",  x_orig=Na2O_r, y_orig=K2O_r)
    scatter(axes[0,2],Na2O,Na2O+K2O, gl,cm,_lbl("Na2O","Na₂O"),"Na₂O+K₂O",f"{_lbl('Na2O','Na₂O')} vs {_lbl('Na2O','Na₂O')} + {_lbl('K2O','K₂O')}",active,
            x_col="Na2O", y_col=None,   x_orig=Na2O_r, y_orig=None)
    scatter(axes[1,0],K2O, P2O5,     gl,cm,_lbl("K2O","K₂O"),_lbl("P2O5","P₂O₅"),_title("K2O", "P2O5", "K₂O", "P₂O₅"),active,
            x_col="K2O",  y_col="P2O5", x_orig=K2O_r,  y_orig=P2O5_r)
    ternary_scatter(axes[1,1],Na2O,CaO,K2O+MgO,gl,cm,
                    "Na₂O","CaO","K₂O+MgO","Na₂O – CaO – K₂O+MgO",active)
    axes[1,2].axis("off")
    excl_count = (~active).sum()
    if excl_count:
        axes[1,2].text(0.5, 0.5,
                       f"{excl_count} sample{'s' if excl_count>1 else ''}\nexcluded",
                       ha="center", va="center", fontsize=11,
                       color="#888", transform=axes[1,2].transAxes)
    fig.tight_layout(rect=[0,0,1,.96])
    return fig

def make_sand_figure(data, n, sl, active=None, col_units=None, conv_factors=None):
    if active is None:
        active = np.ones(n, dtype=bool)
    if col_units is None:
        col_units = {}
    if conv_factors is None:
        conv_factors = {}
    def _title(x_col, y_col, base_x, base_y):
        x = _lbl(x_col, base_x) if x_col else base_x
        y = _lbl(y_col, base_y) if y_col else base_y
        return f"{x} vs {y}"
    def _f(name):
        if not col_units.get(name): return 1.0
        return (10000.0 / conv_factors[name][1]) if name in conv_factors else 1e4
    def _lbl(col, pretty):
        if col_units.get(col):
            return f"{conv_factors[col][0]} (ppm)" if col in conv_factors else f"{pretty} (ppm)"
        return f"{pretty} (wt%)"
    Al_r = gcol(data,"Al2O3",n); Ti_r = gcol(data,"TiO2",n)
    Si_r = gcol(data,"SiO2",n);  Mg_r = gcol(data,"MgO",n)
    Fe_r = gcol(data,"Fe2O3",n); Ca_r = gcol(data,"CaO",n)
    Mn_r = gcol(data,"MnO",n)
    Al = Al_r*_f("Al2O3"); Ti = Ti_r*_f("TiO2")
    Si = Si_r*_f("SiO2");  Mg = Mg_r*_f("MgO")
    Fe = Fe_r*_f("Fe2O3"); Ca = Ca_r*_f("CaO")
    Mn = Mn_r*_f("MnO")
    Sr = gppm(data,"Sr",n); Zr = gppm(data,"Zr",n)   # always ppm
    Ce = gppm(data,"Ce",n); La = gppm(data,"La",n)
    with np.errstate(divide="ignore",invalid="ignore"):
        SrCa = np.where(Ca>0, Sr/Ca,       np.nan)
        CeLa = np.where(La>0, Ce/La,       np.nan)
        ZrSi = np.where(Si>0, Zr/Si,       np.nan)
        AlSi = np.where(Si>0, Al/Si,       np.nan)
        TiAl = np.where(Al>0, Ti/Al,       np.nan)
        MgFe = np.where(Fe>0, (Mg/Fe)*0.1, np.nan)
    fig, axes = plt.subplots(2, 3, figsize=(16,9), facecolor="#f8f8f8")
    fig.suptitle("Sand Provenance Plots", fontsize=12, fontweight="bold")
    cm = SAND_COLORS
    scatter(axes[0,0],Sr,  Ca,  sl,cm,"Sr (ppm)",_lbl("CaO","CaO"),_title(None, "CaO", "Sr (ppm)", "CaO"),active,
            x_col=None,    y_col="CaO",   x_orig=None,  y_orig=Ca_r)
    scatter(axes[0,1],Sr,  Zr,  sl,cm,"Sr (ppm)","Zr (ppm)","Sr (ppm) vs Zr (ppm)",active)
    scatter(axes[0,2],Mn,  SrCa,sl,cm,_lbl("MnO","MnO"),f"Sr/CaO ({_lbl('CaO','CaO')})",_title("MnO", None, "MnO", f"Sr/CaO ({_lbl('CaO','CaO')})"),active,
            x_col="MnO",   y_col=None,    x_orig=Mn_r,  y_orig=None)
    scatter(axes[1,0],ZrSi,CeLa,sl,cm,f"Zr(ppm)/{_lbl('SiO2','SiO₂')}","Ce/La",f"Zr(ppm)/{_lbl('SiO2','SiO₂')} vs Ce/La",active)
    scatter(axes[1,1],AlSi,TiAl,sl,cm,"Al₂O₃/SiO₂","TiO₂/Al₂O₃",
            f"{_lbl('Al2O3','Al₂O₃')}/{_lbl('SiO2','SiO₂')} vs {_lbl('TiO2','TiO₂')}/{_lbl('Al2O3','Al₂O₃')}",active)
    ternary_scatter(axes[1,2],MgFe,TiAl,AlSi,sl,cm,
                    "(MgO/Fe₂O₃)×0.1","TiO₂/Al₂O₃","Al₂O₃/SiO₂",
                    "(MgO/Fe₂O₃)×0.1 – TiO₂/Al₂O₃ – Al₂O₃/SiO₂",active)
    fig.tight_layout(rect=[0,0,1,.96])
    return fig

# ═════════════════════════════════════════════════════════════════════════════
#  GUI THEME
# ═════════════════════════════════════════════════════════════════════════════

APP_BG   = "#1e1e2e"
PANEL_BG = "#2a2a3e"
ACCENT   = "#7c6af7"
TEXT     = "#e8e8f0"
TEXT_DIM = "#888899"
DROP_BG  = "#252538"
DROP_BOR = "#4a4a6a"
SEL_RING = "#ffff44"
EXCL_FG  = "#505060"   # grayed-out foreground for excluded rows
EXCL_BG  = "#181826"   # grayed-out background

# ═════════════════════════════════════════════════════════════════════════════
#  WIDGETS
# ═════════════════════════════════════════════════════════════════════════════

class PlotTab(tk.Frame):
    """
    Hosts a matplotlib Figure with navigation toolbar.
    LEFT-click  → on_pick(sample_idx)
    RIGHT-click → on_exclude(sample_idx)
    highlight_samples / clear_highlight manage the yellow selection rings.
    replace_figure swaps in a freshly built figure (exclusion refresh).
    """

    def __init__(self, parent, figure, on_pick=None, on_exclude=None, **kw):
        super().__init__(parent, bg=APP_BG, **kw)
        self._on_pick    = on_pick
        self._on_exclude = on_exclude
        self._sel_artists = []
        self._setup_canvas(figure)

    # ── canvas setup / replacement ────────────────────────────────────────────

    def _setup_canvas(self, figure):
        """Build (or rebuild) canvas + toolbar for a given figure."""
        canvas = FigureCanvasTkAgg(figure, master=self)
        canvas.draw()

        tb_frame = tk.Frame(self, bg=PANEL_BG)
        tb_frame.pack(side=tk.BOTTOM, fill=tk.X)
        tb = NavigationToolbar2Tk(canvas, tb_frame)
        tb.config(background=PANEL_BG)
        for w in tb.winfo_children():
            try: w.config(bg=PANEL_BG, fg=TEXT)
            except: pass
        tb.update()

        canvas.get_tk_widget().pack(side=tk.TOP, fill=tk.BOTH, expand=True)
        self.canvas = canvas
        canvas.mpl_connect("pick_event", self._on_pick_event)

    def replace_figure(self, new_fig):
        """Swap in a new figure (called after exclusion set changes)."""
        self._sel_artists.clear()
        for w in self.winfo_children():
            w.destroy()
        self._setup_canvas(new_fig)

    # ── pick event ────────────────────────────────────────────────────────────

    def _on_pick_event(self, event):
        artist = event.artist
        if not hasattr(artist, "_sample_indices") or len(event.ind) == 0:
            return
        sample_idx = int(artist._sample_indices[event.ind[0]])
        btn = event.mouseevent.button   # 1 = left, 3 = right
        if btn == 1 and self._on_pick:
            self._on_pick(sample_idx)
        elif btn == 3 and self._on_exclude:
            self._on_exclude(sample_idx)

    # ── selection highlight (yellow rings) ───────────────────────────────────

    def highlight_samples(self, indices):
        for a in self._sel_artists:
            try: a.remove()
            except ValueError: pass
        self._sel_artists.clear()
        idx_set = set(indices)
        for ax in self.canvas.figure.axes:
            for child in ax.get_children():
                if not hasattr(child, "_sample_indices"):
                    continue
                for p, si in enumerate(child._sample_indices):
                    if si not in idx_set:
                        continue
                    offsets = child.get_offsets().data
                    if p < len(offsets):
                        x, y = offsets[p]
                        ring = ax.scatter([x],[y], s=220,
                                          facecolors="none",
                                          edgecolors=SEL_RING,
                                          linewidths=2.5, zorder=10)
                        self._sel_artists.append(ring)
        self.canvas.draw_idle()

    def highlight_sample(self, sample_idx):
        self.highlight_samples([sample_idx])

    def update_col_units(self, col_units, conv_factors):
        """Rescale existing scatter artists and labels in-place — no canvas swap."""
        def _factor(col):
            if not col or not col_units.get(col): return 1.0
            return (10000.0 / conv_factors[col][1]) if col in conv_factors else 1e4
        def _lbl(col, base):
            if col and col_units.get(col):
                return f"{conv_factors[col][0]} (ppm)" if col in conv_factors else f"{col} (ppm)"
            return base
        for ax in self.canvas.figure.axes:
            x_col = getattr(ax, '_x_col', None)
            y_col = getattr(ax, '_y_col', None)
            if x_col is None and y_col is None:
                continue
            fx, fy = _factor(x_col), _factor(y_col)
            for child in ax.get_children():
                if not hasattr(child, '_x_orig'):
                    continue
                new_x = child._x_orig * fx
                new_y = child._y_orig * fy
                child.set_offsets(np.c_[new_x, new_y])
            ax.relim()
            ax.autoscale_view()
            ax.set_xlabel(_lbl(x_col, getattr(ax, '_xlabel_base', ax.get_xlabel())), fontsize=8)
            ax.set_ylabel(_lbl(y_col, getattr(ax, '_ylabel_base', ax.get_ylabel())), fontsize=8)
        self.canvas.draw()

    def clear_highlight(self):
        for a in self._sel_artists:
            try: a.remove()
            except ValueError: pass
        self._sel_artists.clear()
        self.canvas.draw_idle()


# ── Classification table ──────────────────────────────────────────────────────

class TableTab(tk.Frame):
    """Classification results. Right-click any row to exclude/reactivate."""

    def __init__(self, parent, samples, glass_labels, sand_labels,
                 on_reactivate=None, on_toggle_multi=None,
                 on_select=None, on_select_multi=None, **kw):
        super().__init__(parent, bg=APP_BG, **kw)
        self._idx_to_item     = {}
        self._item_to_idx     = {}
        self._original_tag    = {}
        self._on_reactivate   = on_reactivate
        self._on_toggle_multi = on_toggle_multi
        self._on_select       = on_select
        self._on_select_multi = on_select_multi

        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure("Cls.Treeview",
                        background="#2a2a3e", foreground=TEXT,
                        fieldbackground="#2a2a3e", rowheight=26,
                        font=("Segoe UI",9))
        style.configure("Cls.Treeview.Heading",
                        background=ACCENT, foreground="white",
                        font=("Segoe UI",9,"bold"), relief="flat")
        style.map("Cls.Treeview",
                  background=[("selected","#4a4a8a")],
                  foreground=[("selected","white")])

        cols = ("Sample","Glass Provenance","Sand Provenance")
        self.tree = ttk.Treeview(self, columns=cols, show="headings",
                                 style="Cls.Treeview", selectmode="extended")
        self.tree.column("Sample",           width=140, anchor="w", minwidth=80)
        self.tree.column("Glass Provenance", width=200, anchor="w", minwidth=120)
        self.tree.column("Sand Provenance",  width=220, anchor="w", minwidth=140)
        for c in cols:
            self.tree.heading(c, text=c)

        all_colors = {**GLASS_COLORS, **SAND_COLORS}
        for prov, color in all_colors.items():
            self.tree.tag_configure(_stag(prov), foreground=color)
        self.tree.tag_configure("excluded",
                                foreground=EXCL_FG, background=EXCL_BG)

        for i, (s, gl, sa) in enumerate(zip(samples, glass_labels, sand_labels)):
            tag = _stag(sa)
            iid = self.tree.insert("", tk.END, values=(s, gl, sa), tags=(tag,))
            self._idx_to_item[i]   = iid
            self._item_to_idx[iid] = i
            self._original_tag[i]  = tag

        vsb = ttk.Scrollbar(self, orient="vertical",   command=self.tree.yview)
        hsb = ttk.Scrollbar(self, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)
        vsb.pack(side=tk.RIGHT,  fill=tk.Y)
        hsb.pack(side=tk.BOTTOM, fill=tk.X)
        self.tree.pack(fill=tk.BOTH, expand=True)

        bar = tk.Frame(self, bg=PANEL_BG, pady=5)
        bar.pack(fill=tk.X)
        tk.Label(bar, text="Glass: " + _summary(glass_labels),
                 bg=PANEL_BG, fg=TEXT_DIM, font=("Segoe UI",8)
                 ).pack(side=tk.LEFT, padx=10)
        tk.Label(bar, text="Sand: "  + _summary(sand_labels),
                 bg=PANEL_BG, fg=TEXT_DIM, font=("Segoe UI",8)
                 ).pack(side=tk.LEFT, padx=10)
        tk.Label(bar, text="Right-click to exclude/reactivate  •  Ctrl/Shift+click for multi-select",
                 bg=PANEL_BG, fg=TEXT_DIM, font=("Segoe UI",8,"italic")
                 ).pack(side=tk.RIGHT, padx=12)

        self.tree.bind("<Button-3>",       self._on_rightclick)
        self.tree.bind("<ButtonRelease-1>", self._on_leftclick)

    # ── public interface ──────────────────────────────────────────────────────

    def select_by_index(self, idx):
        iid = self._idx_to_item.get(idx)
        if iid:
            self.tree.selection_set(iid)
            self.tree.see(iid)

    def select_by_indices(self, idxs):
        iids = [self._idx_to_item[i] for i in idxs if i in self._idx_to_item]
        if iids:
            self.tree.selection_set(*iids)
            self.tree.see(iids[0])

    def update_exclusions(self, excluded: set):
        for idx, iid in self._idx_to_item.items():
            if idx in excluded:
                self.tree.item(iid, tags=("excluded",))
            else:
                self.tree.item(iid, tags=(self._original_tag[idx],))
        self.tree.selection_set([])

    def export_csv(self, path):
        with open(path, "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["Sample","Glass_Provenance","Sand_Provenance"])
            for iid in self.tree.get_children():
                w.writerow(self.tree.item(iid,"values"))

    # ── click handlers ────────────────────────────────────────────────────────

    def _on_leftclick(self, event):
        if event.state & (0x0004 | 0x0001):   # Ctrl or Shift held
            self.after(0, self._fire_multi)
            return
        iid = self.tree.identify_row(event.y)
        if not iid:
            return
        idx = self._item_to_idx.get(iid)
        if idx is not None and self._on_select:
            self._on_select(idx)

    def _fire_multi(self):
        indices = [self._item_to_idx[iid] for iid in self.tree.selection()
                   if iid in self._item_to_idx]
        if indices and self._on_select_multi:
            self._on_select_multi(indices)

    def _on_rightclick(self, event):
        iid = self.tree.identify_row(event.y)
        if not iid:
            return
        selected = self.tree.selection()
        if iid in selected and len(selected) > 1:
            indices = [self._item_to_idx[s] for s in selected if s in self._item_to_idx]
            if indices and self._on_toggle_multi:
                self._on_toggle_multi(indices)
        else:
            idx = self._item_to_idx.get(iid)
            if idx is not None and self._on_reactivate:
                self._on_reactivate(idx)


# ── Raw data table ────────────────────────────────────────────────────────────

class RawDataTab(tk.Frame):
    """Full data grid. Right-click any row to exclude/reactivate."""

    def __init__(self, parent, data, n, samples,
                 on_reactivate=None, on_toggle_multi=None,
                 on_select=None, on_select_multi=None,
                 on_unit_toggle=None, conv_factors=None, **kw):
        super().__init__(parent, bg=APP_BG, **kw)
        self._idx_to_item     = {}
        self._item_to_idx     = {}
        self._on_reactivate   = on_reactivate
        self._on_toggle_multi = on_toggle_multi
        self._on_select       = on_select
        self._on_select_multi = on_select_multi
        self._on_unit_toggle  = on_unit_toggle
        self._data            = data
        self._conv_factors    = conv_factors or {}   # oxide -> (element, factor)
        self._col_ppm         = {}                   # col_name -> bool

        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure("Raw.Treeview",
                        background="#1e1e30", foreground=TEXT,
                        fieldbackground="#1e1e30", rowheight=22,
                        font=("Consolas",8))
        style.configure("Raw.Treeview.Heading",
                        background="#333355", foreground=TEXT,
                        font=("Segoe UI",8,"bold"), relief="flat")
        style.map("Raw.Treeview",
                  background=[("selected","#4a4a8a")],
                  foreground=[("selected","white")])

        elem_cols = [c for c in data if c != "Sample"
                     and isinstance(data[c], np.ndarray)]
        self._elem_cols = elem_cols
        all_cols  = ["Sample"] + elem_cols

        self.tree = ttk.Treeview(self, columns=all_cols, show="headings",
                                 style="Raw.Treeview", selectmode="extended")
        self.tree.column("Sample", width=110, minwidth=70, anchor="w")
        self.tree.heading("Sample", text="Sample")
        for c in elem_cols:
            self.tree.column(c, width=72, minwidth=50, anchor="e", stretch=False)
            self.tree.heading(c, text=c)

        self.tree.tag_configure("odd",      background="#222236", foreground=TEXT)
        self.tree.tag_configure("even",     background="#1e1e2e", foreground=TEXT)
        self.tree.tag_configure("excluded", background=EXCL_BG,  foreground=EXCL_FG)

        for i, s in enumerate(samples):
            row = [s] + [_fmt(data[c][i] if i < len(data[c]) else np.nan)
                         for c in elem_cols]
            base_tag = "odd" if i % 2 else "even"
            iid = self.tree.insert("", tk.END, values=row, tags=(base_tag,))
            self._idx_to_item[i]   = iid
            self._item_to_idx[iid] = i

        vsb = ttk.Scrollbar(self, orient="vertical",   command=self.tree.yview)
        hsb = ttk.Scrollbar(self, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)
        vsb.pack(side=tk.RIGHT,  fill=tk.Y)
        hsb.pack(side=tk.BOTTOM, fill=tk.X)
        self.tree.pack(fill=tk.BOTH, expand=True)

        bar = tk.Frame(self, bg=PANEL_BG, pady=5)
        bar.pack(fill=tk.X)
        tk.Label(bar,
                 text=f"  {n} samples  ×  {len(elem_cols)} element columns  "
                      f"(wt%;  trace × 10 000 = ppm)",
                 bg=PANEL_BG, fg=TEXT_DIM, font=("Segoe UI",8)
                 ).pack(side=tk.LEFT, padx=6)
        tk.Label(bar, text="Right-click to exclude/reactivate  •  Ctrl/Shift+click for multi-select",
                 bg=PANEL_BG, fg=TEXT_DIM, font=("Segoe UI",8,"italic")
                 ).pack(side=tk.RIGHT, padx=12)

        self.tree.bind("<Button-3>",       self._on_rightclick)
        self.tree.bind("<ButtonRelease-1>", self._on_leftclick)

    # ── public interface ──────────────────────────────────────────────────────

    def select_by_index(self, idx):
        iid = self._idx_to_item.get(idx)
        if iid:
            self.tree.selection_set(iid)
            self.tree.see(iid)

    def select_by_indices(self, idxs):
        iids = [self._idx_to_item[i] for i in idxs if i in self._idx_to_item]
        if iids:
            self.tree.selection_set(*iids)
            self.tree.see(iids[0])

    def update_exclusions(self, excluded: set):
        for idx, iid in self._idx_to_item.items():
            if idx in excluded:
                self.tree.item(iid, tags=("excluded",))
            else:
                base = "odd" if idx % 2 else "even"
                self.tree.item(iid, tags=(base,))
        self.tree.selection_set([])

    # ── click handlers ────────────────────────────────────────────────────────

    def _on_leftclick(self, event):
        if event.state & (0x0004 | 0x0001):   # Ctrl or Shift held
            self.after(0, self._fire_multi)
            return
        iid = self.tree.identify_row(event.y)
        if not iid:
            return
        idx = self._item_to_idx.get(iid)
        if idx is not None and self._on_select:
            self._on_select(idx)

    def _fire_multi(self):
        indices = [self._item_to_idx[iid] for iid in self.tree.selection()
                   if iid in self._item_to_idx]
        if indices and self._on_select_multi:
            self._on_select_multi(indices)

    def _toggle_col_unit(self, col_name):
        self._col_ppm[col_name] = not self._col_ppm.get(col_name, False)
        is_ppm = self._col_ppm[col_name]
        # Determine scale factor and column header
        if col_name in self._conv_factors:
            element, factor = self._conv_factors[col_name]
            f       = (10000.0 / factor) if is_ppm else 1.0
            heading = f"{col_name} → {element} (ppm)" if is_ppm else col_name
        else:
            f       = 1e4 if is_ppm else 1.0
            heading = f"{col_name} (ppm)" if is_ppm else col_name
        self.tree.heading(col_name, text=heading)
        arr = self._data.get(col_name)
        if arr is None:
            return
        col_idx = list(self.tree["columns"]).index(col_name)
        for idx, iid in self._idx_to_item.items():
            v    = arr[idx] if idx < len(arr) else np.nan
            vals = list(self.tree.item(iid, "values"))
            vals[col_idx] = _fmt(v * f)
            self.tree.item(iid, values=tuple(vals))
        if self._on_unit_toggle:
            self._on_unit_toggle(dict(self._col_ppm), col_name)

    def _on_rightclick(self, event):
        if self.tree.identify_region(event.x, event.y) == "heading":
            col_id  = self.tree.identify_column(event.x)
            col_idx = int(col_id[1:]) - 1
            cols    = list(self.tree["columns"])
            if 0 <= col_idx < len(cols) and cols[col_idx] != "Sample":
                self._toggle_col_unit(cols[col_idx])
            return
        iid = self.tree.identify_row(event.y)
        if not iid:
            return
        selected = self.tree.selection()
        if iid in selected and len(selected) > 1:
            indices = [self._item_to_idx[s] for s in selected if s in self._item_to_idx]
            if indices and self._on_toggle_multi:
                self._on_toggle_multi(indices)
        else:
            idx = self._item_to_idx.get(iid)
            if idx is not None and self._on_reactivate:
                self._on_reactivate(idx)


# ── helpers ───────────────────────────────────────────────────────────────────

def _stag(s):
    return s.replace(" ","_").replace("/","_").replace("+","_")

def _summary(labels):
    c = {}
    for lb in labels:
        c[lb] = c.get(lb, 0) + 1
    return "  |  ".join(f"{k}: {v}" for k,v in sorted(c.items()))

def _fmt(v):
    if v is None or (isinstance(v, float) and np.isnan(v)):
        return ""
    return f"{v:.5g}" if v != 0.0 else "0"


# ═════════════════════════════════════════════════════════════════════════════
#  MAIN APP WINDOW
# ═════════════════════════════════════════════════════════════════════════════

class GlassApp(_BASE):

    def __init__(self):
        super().__init__()
        self.title("Ancient Glass Analysis")
        self.geometry("1200x780")
        self.minsize(900, 600)
        self.configure(bg=APP_BG)
        try: self.iconbitmap(default="")
        except: pass

        self._data      = None
        self._n         = 0
        self._file      = ""
        self._figs      = []
        self._plot_tabs = []
        self._class_tab = None
        self._raw_tab   = None
        self._gl        = None
        self._sl        = None
        self._excluded    = set()
        self._col_units   = {}   # col_name -> bool (True = ppm)
        self._conv_factors = {}  # oxide -> (element, factor)

        self.protocol("WM_DELETE_WINDOW", self._on_close)

        self._build_header()
        self._build_drop_zone()

        if HAS_DND:
            self.drop_target_register(DND_FILES)
            self.dnd_bind("<<Drop>>", self._on_drop)

    # ── header / drop zone ────────────────────────────────────────────────────

    def _build_header(self):
        hdr = tk.Frame(self, bg=PANEL_BG, pady=10)
        hdr.pack(fill=tk.X)
        tk.Label(hdr, text="⬡  Ancient Glass Geochemical Analysis",
                 bg=PANEL_BG, fg=TEXT,
                 font=("Segoe UI",13,"bold")).pack(side=tk.LEFT, padx=16)
        self._status = tk.Label(hdr, text="No file loaded",
                                bg=PANEL_BG, fg=TEXT_DIM,
                                font=("Segoe UI",9))
        self._status.pack(side=tk.RIGHT, padx=16)

    def _build_drop_zone(self):
        self._drop_frame = tk.Frame(self, bg=APP_BG)
        self._drop_frame.pack(fill=tk.BOTH, expand=True)
        card = tk.Frame(self._drop_frame, bg=DROP_BG,
                        highlightbackground=DROP_BOR, highlightthickness=2)
        card.place(relx=0.5, rely=0.5, anchor="center",
                   relwidth=0.52, relheight=0.62)
        tk.Label(card, text="📂", font=("Segoe UI Emoji",48),
                 bg=DROP_BG, fg=ACCENT).pack(pady=(38,8))
        if HAS_DND:
            tk.Label(card, text="Drag & drop a CSV or XLSX file here",
                     bg=DROP_BG, fg=TEXT,
                     font=("Segoe UI",14,"bold")).pack()
            tk.Label(card, text="or click the button below",
                     bg=DROP_BG, fg=TEXT_DIM,
                     font=("Segoe UI",10)).pack(pady=(4,22))
        else:
            tk.Label(card,
                     text="pip install tkinterdnd2  to enable drag-and-drop\n"
                          "Use the button below to open a file",
                     bg=DROP_BG, fg=TEXT_DIM,
                     font=("Segoe UI",10), justify="center").pack(pady=(4,22))
        tk.Button(card, text="  Open File…  ",
                  bg=ACCENT, fg="white", activebackground="#9a8fff",
                  font=("Segoe UI",11,"bold"), relief="flat",
                  cursor="hand2", padx=16, pady=8,
                  command=self._open_dialog).pack()
        tk.Label(card, text="Supported: CSV, XLSX",
                 bg=DROP_BG, fg=TEXT_DIM,
                 font=("Segoe UI",8)).pack(pady=(18,0))
        if HAS_DND:
            card.drop_target_register(DND_FILES)
            card.dnd_bind("<<Drop>>", self._on_drop)
            card.dnd_bind("<<DragEnter>>",
                lambda e: card.config(highlightbackground=ACCENT, highlightthickness=3))
            card.dnd_bind("<<DragLeave>>",
                lambda e: card.config(highlightbackground=DROP_BOR, highlightthickness=2))

    # ── analysis view ─────────────────────────────────────────────────────────

    def _build_analysis_view(self):
        """Build the tabbed view from scratch (called on first load)."""
        if hasattr(self, "_analysis_frame"):
            self._analysis_frame.destroy()
        for fig in self._figs:
            plt.close(fig)
        self._figs.clear()
        self._plot_tabs.clear()
        self._excluded.clear()

        self._analysis_frame = tk.Frame(self, bg=APP_BG)
        self._analysis_frame.pack(fill=tk.BOTH, expand=True)

        # Top bar
        bar = tk.Frame(self._analysis_frame, bg=PANEL_BG, pady=6)
        bar.pack(fill=tk.X)
        tk.Label(bar, text=f"  {os.path.basename(self._file)}",
                 bg=PANEL_BG, fg=ACCENT,
                 font=("Segoe UI",9,"bold")).pack(side=tk.LEFT)
        tk.Button(bar, text="Reset exclusions",
                  bg=PANEL_BG, fg=TEXT_DIM, relief="flat", cursor="hand2",
                  font=("Segoe UI",9), command=self._reset_exclusions
                  ).pack(side=tk.RIGHT, padx=4)
        tk.Button(bar, text="Open another file",
                  bg=PANEL_BG, fg=TEXT_DIM, relief="flat", cursor="hand2",
                  font=("Segoe UI",9), command=self._open_dialog
                  ).pack(side=tk.RIGHT, padx=4)
        tk.Button(bar, text="Export classification CSV…",
                  bg=PANEL_BG, fg=TEXT_DIM, relief="flat", cursor="hand2",
                  font=("Segoe UI",9), command=self._export_csv
                  ).pack(side=tk.RIGHT, padx=4)

        # Notebook style
        ns = ttk.Style()
        ns.theme_use("clam")
        ns.configure("Dark.TNotebook", background=APP_BG, borderwidth=0)
        ns.configure("Dark.TNotebook.Tab",
                     background=PANEL_BG, foreground=TEXT_DIM,
                     padding=[14,6], font=("Segoe UI",9))
        ns.map("Dark.TNotebook.Tab",
               background=[("selected",ACCENT)],
               foreground=[("selected","white")])

        self._nb = ttk.Notebook(self._analysis_frame, style="Dark.TNotebook")
        self._nb.pack(fill=tk.BOTH, expand=True, padx=6, pady=6)
        self._nb.bind("<<NotebookTabChanged>>", self._on_tab_changed)

        self._gl = classify_glass(self._data, self._n)
        self._sl = classify_sand(self._data,  self._n)
        samples  = self._data.get("Sample", [f"S{i+1}" for i in range(self._n)])

        self._update_status()

        self._col_units = {}
        active = np.ones(self._n, dtype=bool)
        fig1 = make_flux_figure(self._data, self._n, self._gl, active, self._col_units, self._conv_factors)
        fig2 = make_sand_figure(self._data, self._n, self._sl, active, self._col_units, self._conv_factors)
        self._figs = [fig1, fig2]

        pt1 = PlotTab(self._nb, fig1,
                      on_pick=self._select_sample,
                      on_exclude=self._toggle_exclude)
        pt2 = PlotTab(self._nb, fig2,
                      on_pick=self._select_sample,
                      on_exclude=self._toggle_exclude)
        self._plot_tabs = [pt1, pt2]

        self._class_tab = TableTab(self._nb, samples,
                                   self._gl, self._sl,
                                   on_reactivate=self._toggle_exclude,
                                   on_toggle_multi=self._toggle_exclude_multi,
                                   on_select=self._select_from_table,
                                   on_select_multi=self._select_multi_from_table)
        self._raw_tab   = RawDataTab(self._nb, self._data, self._n, samples,
                                     on_reactivate=self._toggle_exclude,
                                     on_toggle_multi=self._toggle_exclude_multi,
                                     on_select=self._select_from_table,
                                     on_select_multi=self._select_multi_from_table,
                                     on_unit_toggle=self._on_raw_unit_toggle,
                                     conv_factors=self._conv_factors)

        self._nb.add(pt1,             text="  Flux Plots  ")
        self._nb.add(pt2,             text="  Sand Provenance  ")
        self._nb.add(self._class_tab, text="  Classification  ")
        self._nb.add(self._raw_tab,   text="  Raw Data  ")

    # ── exclusion management ──────────────────────────────────────────────────

    _FLUX_COLS = {"Na2O","K2O","MgO","CaO","P2O5"}
    _SAND_COLS = {"Al2O3","TiO2","SiO2","Fe2O3","MnO","MgO","CaO"}

    def _on_tab_changed(self, *_):
        idx = self._nb.index("current")
        if self._plot_tabs and 0 <= idx < len(self._plot_tabs):
            self._plot_tabs[idx].canvas.draw()   # synchronous — widget is now visible

    def _on_raw_unit_toggle(self, col_units, changed_col):
        self._col_units = {}

        for col, val in col_units.items():
            self._col_units[col] = val
            if col in ELEM_TO_OXIDE:
                self._col_units[ELEM_TO_OXIDE[col]] = val

        changed_oxide = ELEM_TO_OXIDE.get(changed_col, changed_col)

        if changed_oxide in (self._FLUX_COLS | self._SAND_COLS):
            self._refresh_plots(preserve_tab=True)

    def _toggle_exclude(self, idx):
        """Exclude or reactivate a single sample, then refresh."""
        if idx in self._excluded:
            self._excluded.discard(idx)
        else:
            self._excluded.add(idx)
        self._refresh_plots()

    def _toggle_exclude_multi(self, indices):
        """Toggle all indices at once, then refresh a single time."""
        for idx in indices:
            if idx in self._excluded:
                self._excluded.discard(idx)
            else:
                self._excluded.add(idx)
        self._refresh_plots()

    def _reset_exclusions(self):
        self._excluded.clear()
        self._refresh_plots()

    def _refresh_plots(self, preserve_tab=False):
        """Rebuild figures with current exclusion set; update table row tags."""
        current_tab = self._nb.index("current") if preserve_tab else None

        active = np.ones(self._n, dtype=bool)
        for i in self._excluded:
            active[i] = False

        for fig in self._figs:
            plt.close(fig)

        fig1 = make_flux_figure(
            self._data, self._n, self._gl,
            active, self._col_units, self._conv_factors
        )
        fig2 = make_sand_figure(
            self._data, self._n, self._sl,
            active, self._col_units, self._conv_factors
        )

        self._figs = [fig1, fig2]

        self._plot_tabs[0].replace_figure(fig1)
        self._plot_tabs[1].replace_figure(fig2)

        if self._class_tab:
            self._class_tab.update_exclusions(self._excluded)
        if self._raw_tab:
            self._raw_tab.update_exclusions(self._excluded)

        self.update_idletasks()

        if current_tab is not None:
            self._nb.select(current_tab)

        cur = self._nb.index("current")
        if 0 <= cur < len(self._plot_tabs):
            self._plot_tabs[cur].canvas.draw()

        self._update_status()

    # ── selection (left-click) ────────────────────────────────────────────────

    def _select_from_table(self, idx):
        """Table row click: highlight dots in both graphs, sync the other table. No tab switch."""
        for pt in self._plot_tabs:
            pt.highlight_sample(idx)
        if self._class_tab:
            self._class_tab.select_by_index(idx)
        if self._raw_tab:
            self._raw_tab.select_by_index(idx)

    def _select_multi_from_table(self, indices):
        for pt in self._plot_tabs:
            pt.highlight_samples(indices)
        if self._class_tab:
            self._class_tab.select_by_indices(indices)
        if self._raw_tab:
            self._raw_tab.select_by_indices(indices)

    def _select_sample(self, sample_idx):
        for pt in self._plot_tabs:
            pt.highlight_sample(sample_idx)
        if self._class_tab:
            self._class_tab.select_by_index(sample_idx)
        if self._raw_tab:
            self._raw_tab.select_by_index(sample_idx)
        # Switch to Classification tab to show result
        if self._nb.index("current") in (0, 1):
            self._nb.select(2)

    # ── status bar ───────────────────────────────────────────────────────────

    def _update_status(self):
        excl = len(self._excluded)
        active_n = self._n - excl
        gl = self._gl
        self._status.config(
            text=f"{active_n}/{self._n} samples active"
                 + (f"  ({excl} excluded)" if excl else "")
                 + f"  |  Egypt: {(gl=='Egypt').sum()}"
                 f"  Palestine: {(gl=='Palestine').sum()}"
                 f"  Secondary: {(gl=='Secondary').sum()}"
                 f"  Unknown: {(gl=='Unknown').sum()}")

    # ── file handling ─────────────────────────────────────────────────────────

    def _on_drop(self, event):
        path = event.data.strip().strip("{}")
        if "\n" in path:
            path = path.split("\n")[0].strip().strip("{}")
        self._load_file(path)

    def _open_dialog(self):
        path = filedialog.askopenfilename(
            title="Open elemental data file",
            filetypes=[("Data files","*.csv *.xlsx *.xls"),
                       ("CSV","*.csv"),("Excel","*.xlsx *.xls"),
                       ("All files","*.*")])
        if path:
            self._load_file(path)

    def _load_file(self, path):
        if not os.path.isfile(path):
            messagebox.showerror("File not found", f"Cannot open:\n{path}")
            return
        self._status.config(text=f"Loading {os.path.basename(path)}…")
        self.update_idletasks()
        try:
            data, n = load_data(path)
        except Exception as exc:
            messagebox.showerror("Load error", str(exc))
            self._status.config(text="Error loading file")
            return
        self._data         = data
        self._n            = n
        self._file         = path
        self._conv_factors = load_conv_factors(path)
        self._drop_frame.pack_forget()
        self._build_analysis_view()

    def _on_close(self):
        plt.close("all")
        self.destroy()

    def _export_csv(self):
        if not self._class_tab:
            return
        path = filedialog.asksaveasfilename(
            defaultextension=".csv",
            filetypes=[("CSV","*.csv")],
            initialfile=os.path.splitext(os.path.basename(self._file))[0]
                        + "_classification.csv")
        if path:
            self._class_tab.export_csv(path)
            messagebox.showinfo("Exported", f"Saved to:\n{path}")


# ═════════════════════════════════════════════════════════════════════════════

def main():
    app = GlassApp()
    if len(sys.argv) > 1 and os.path.isfile(sys.argv[1]):
        app.after(200, lambda: app._load_file(sys.argv[1]))
    app.mainloop()
    sys.exit(0)

if __name__ == "__main__":
    main()
