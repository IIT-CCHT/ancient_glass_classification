#!/usr/bin/env python3
"""
Ancient Glass Geochemical Analysis — Windows GUI  v1.2
=======================================================
• Drag-and-drop a CSV or XLSX file onto the window.
• LEFT-click a dot  → select row in Classification & Raw Data tables.
• RIGHT-click a dot → exclude sample (dot disappears, tables row grays out,
                      plots are redrawn without it).
• RIGHT-click a table row → exclude sample (or reactivate if already excluded).
• Ctrl+click / Shift+click rows → multi-select; right-click excludes all selected.
• DOUBLE-click any individual graph → pops it out into its own resizable,
                      independent floating window (with pan/zoom/save toolbar).
• Results tab: each classification cell is colored on its own merits (not the
                      whole row) — 🟢 matched, 🟡 near miss within tolerance,
                      ⚪ no match. Double-click a cell to see per-constraint
                      green/yellow/red detail. Tolerance (%) is set in the
                      Rules window and applies to every constraint uniformly.

Install deps once:
    pip install matplotlib numpy tkinterdnd2
"""

import os, sys, csv, json, zipfile, warnings, math, time
import xml.etree.ElementTree as ET
import numpy as np

warnings.filterwarnings("ignore")

import matplotlib
# Agg, not TkAgg: figures are only ever embedded via FigureCanvasTkAgg, never
# shown by pyplot. With TkAgg, plt.subplots() calls Win32 GetForegroundWindow and
# crashes ("PyCapsule_New called with null pointer", matplotlib 3.9.0) whenever
# no window has focus — e.g. switching to another app while a file loads.
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk
from matplotlib.ticker import FuncFormatter
from matplotlib.collections import PathCollection
from matplotlib.lines import Line2D
from matplotlib.text import Text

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
    "Levantine":              "#3F51B5",
    "Syro-Palestinian coast": "#7986CB",
    "Egypt":                  "#FF5722",
    "Coastal":                "#00BCD4",
    "Inland":                 "#8BC34A",
    "Alexandria":             "#9C27B0",
    "Apulia/Basilicata":      "#009688",
    "Unknown":                "#9E9E9E",
}
FLUX_COLORS = {
    "Plant ash":    "#4CAF50",
    "Natron":       "#2196F3",
    "Mixed alkali": "#FF9800",
    "Unknown":      "#9E9E9E",
}
DETAIL_COLORS = {
    "Roman Sb":    "#1565C0",
    "Roman Mn":    "#2E7D32",
    "Roman Sb-Mn": "#6A1B9A",
    "Levantine I": "#E65100",
    "Levantine II":"#BF360C",
    "Egypt I":     "#F9A825",
    "HIMT":        "#B71C1C",
    "HIMTa":       "#880E4F",
    "HIMTb":       "#D84315",
    "HLIMT":       "#4E342E",
    "Foy Group 1": "#00695C",
    "Foy Group 2": "#006064",
    "Unknown":     "#9E9E9E",
}
OXIDE_TO_ELEM = {
    "SiO2":"Si","Na2O":"Na","Al2O3":"Al","K2O":"K","CaO":"Ca",
    "MgO":"Mg","Fe2O3":"Fe","FeO":"Fe","TiO2":"Ti","P2O5":"P",
    "MnO":"Mn","Cr2O3":"Cr",
}

ELEM_TO_OXIDES = {
    "Na": ["Na2O"],
    "K":  ["K2O"],
    "Mg": ["MgO"],
    "Ca": ["CaO"],
    "Al": ["Al2O3"],
    "Si": ["SiO2"],
    "Ti": ["TiO2"],
    "P":  ["P2O5"],

    # eccezioni
    "Fe": ["FeO", "Fe2O3"],
    "Mn": ["MnO", "MnO2"],
    "Pb": ["PbO", "PbO2"],
}

# Populated by load_conv_factors on file load — used by gppm and figure builders
# Fattori stoichiometrici da "Fattori di conversione" (Aquileia informazioni.xlsx).
# Sempre disponibili anche senza file xlsx — load_conv_factors li aggiorna/estende.
# Formula: element_ppm = (oxide_wt% / factor) * 10000
_BUILTIN_FACTORS: dict = {
    "Ag2O":  ("Ag", 1.0741), "Al2O3": ("Al", 1.8895), "As2O3": ("As", 1.3203),
    "Au2O":  ("Au", 1.0406), "B2O3":  ("B",  3.2202), "BaO":   ("Ba", 1.1165),
    "BeO":   ("Be", 2.7758), "Bi2O5": ("Bi", 1.1914), "CaO":   ("Ca", 1.3992),
    "CdO":   ("Cd", 1.1423), "CeO2":  ("Ce", 1.2284), "CoO":   ("Co", 1.2715),
    "Cr2O3": ("Cr", 1.4615), "Cs2O":  ("Cs", 1.0602), "CuO":   ("Cu", 1.2518),
    "Dy2O3": ("Dy", 1.1477), "Er2O3": ("Er", 1.1435), "Eu2O3": ("Eu", 1.1579),
    "FeO":   ("Fe", 1.2865), "Fe2O3": ("Fe", 1.4297), "Ga2O3": ("Ga", 1.3442),
    "Gd2O3": ("Gd", 1.1526), "GeO2":  ("Ge", 1.4408), "HfO2":  ("Hf", 1.1793),
    "HgO":   ("Hg", 1.0798), "Ho2O3": ("Ho", 1.1455), "In2O3": ("In", 1.2091),
    "IrO":   ("Ir", 1.0832), "K2O":   ("K",  1.2046), "La2O3": ("La", 1.1728),
    "Li2O":  ("Li", 2.1527), "Lu2O3": ("Lu", 1.1371), "MgO":   ("Mg", 1.6582),
    "MnO":   ("Mn", 1.2912), "MnO2":  ("Mn", 1.5825), "MoO3":  ("Mo", 1.5003),
    "Na2O":  ("Na", 1.3480), "Nb2O5": ("Nb", 1.4305), "Nd2O3": ("Nd", 1.1664),
    "NiO":   ("Ni", 1.2725), "OsO":   ("Os", 1.0841), "P2O5":  ("P",  2.2916),
    "PbO":   ("Pb", 1.0772), "PbO2":  ("Pb", 1.1544), "PdO":   ("Pd", 1.1504),
    "Pr2O3": ("Pr", 1.1703), "PtO":   ("Pt", 1.0820), "Rb2O":  ("Rb", 1.0936),
    "ReO":   ("Re", 1.0859), "RhO":   ("Rh", 1.5555), "RuO":   ("Ru", 1.1583),
    "Sb2O5": ("Sb", 1.3284), "Sc2O3": ("Sc", 1.5338), "SeO3":  ("Se", 1.6079),
    "SiO2":  ("Si", 2.1392), "Sm2O3": ("Sm", 1.1596), "SnO2":  ("Sn", 1.2696),
    "SrO":   ("Sr", 1.1826), "Ta2O5": ("Ta", 1.2211), "Tb4O7": ("Tb", 1.1762),
    "TeO3":  ("Te", 1.3762), "ThO2":  ("Th", 1.1379), "TiO2":  ("Ti", 1.6681),
    "Tl2O3": ("Tl", 1.1174), "Tm2O3": ("Tm", 1.1421), "U3O8":  ("U",  1.1792),
    "V2O5":  ("V",  1.7852), "WO3":   ("W",  1.2610), "Y2O3":  ("Y",  1.2699),
    "Yb2O3": ("Yb", 1.1387), "ZnO":   ("Zn", 1.2448), "ZrO2":  ("Zr", 1.3508),
}
_CONV_FACTORS: dict = dict(_BUILTIN_FACTORS)   # aggiornato da load_conv_factors

# ── Classification rules (loaded from JSON) ───────────────────────────────────
_RULES: dict = {}
# General (non sample-specific) tolerance, in percent of each constraint's own
# (max-min) range, used to derive a "yellow" near-miss band around every
# constraint. Stored in the rules JSON under the reserved "__tolerance__" key
# (skipped when RulesWindow iterates _RULES as classification groups).
_TOLERANCE_PCT: float = 10.0
# When frozen by PyInstaller, look next to the .exe so the JSON stays editable;
# otherwise look next to this source file.
if getattr(sys, "frozen", False):
    _APP_DIR = os.path.dirname(sys.executable)
else:
    _APP_DIR = os.path.dirname(os.path.abspath(__file__))
_RULES_PATH: str = os.path.join(_APP_DIR, "classification_rules.json")

# Right-click cycling for multi-form exception elements.
# States: False = original wt%, str = alt oxide wt%, True = element ppm
# Order per spec: oxide → alt-oxide → element-ppm → oxide
_OXIDE_CYCLES: dict = {
    "Fe2O3": (False, "FeO",   True),
    "FeO":   (False, "Fe2O3", True),
    "MnO":   (False, "MnO2",  True),
    "MnO2":  (False, "MnO",   True),
    "PbO":   (False, "PbO2",  True),
    "PbO2":  (False, "PbO",   True),
}
_DEFAULT_CYCLE      = (False, True)   # oxide columns: wt% ↔ element ppm
_DEFAULT_CYCLE_PLOT = (True, False)   # element columns in plots: ppm ↔ wt% (swapped default)

# Cicli per Raw Data (partono da False = raw wt%)
_ELEM_CYCLES: dict = {
    "Fe": (False, "FeO",  "Fe2O3"),
    "Mn": (False, "MnO",  "MnO2"),
    "Pb": (False, "PbO",  "PbO2"),
}
# Cicli per assi dei plot (partono da True = ppm, il default per elementi)
_ELEM_CYCLES_PLOT: dict = {
    "Fe": (True, "FeO",  "Fe2O3"),
    "Mn": (True, "MnO",  "MnO2"),
    "Pb": (True, "PbO",  "PbO2"),
}

_SUB = str.maketrans("0123456789", "₀₁₂₃₄₅₆₇₈₉")
_SUP = str.maketrans("0123456789-", "⁰¹²³⁴⁵⁶⁷⁸⁹⁻")

def _prettify(name: str) -> str:
    """Al₂O₃, MnO₂, B₂O₃ …  (subscript digits)."""
    return name.translate(_SUB)

def _eng_fmt(x, _pos):
    """Tick formatter: |x| ≥ 1000 or |x| < 0.001 shown as n×10ᵏ with Unicode superscripts."""
    if x == 0:
        return "0"
    abs_x = abs(x)
    if 0.001 <= abs_x < 1000:
        return f"{x:g}"
    exp = int(math.floor(math.log10(abs_x)))
    coeff = x / 10 ** exp
    exp_str = str(exp).translate(_SUP)
    rounded = int(round(coeff))
    if abs(coeff - rounded) < 0.05:
        return f"10{exp_str}" if rounded == 1 else f"{rounded}×10{exp_str}"
    return f"{coeff:.1f}×10{exp_str}"

_ENG_FORMATTER = FuncFormatter(_eng_fmt)

def _col_type(col_name: str, conv_factors: dict):
    """Return ('oxide', col_name) | ('element', oxide_name) | ('unknown', None)."""
    if col_name in conv_factors:
        return "oxide", col_name
    for oxide, (elem, _) in conv_factors.items():
        if elem == col_name:
            return "element", oxide
    return "unknown", None

def get_as_oxide(data, oxide, n):
    # 1. Direct match
    if oxide in data and isinstance(data[oxide], np.ndarray):
        return np.nan_to_num(data[oxide].copy(), nan=0.0)

    if oxide not in _CONV_FACTORS:
        return np.zeros(n)

    elem, factor = _CONV_FACTORS[oxide]

    # 2. Element ppm column → oxide wt%  (ppm / 10000 * factor)
    if elem in data and isinstance(data[elem], np.ndarray):
        return np.nan_to_num(data[elem].copy(), nan=0.0) / 10000.0 * factor

    # 3. Alternative oxide of the same element (e.g. Fe2O3 when asked for FeO)
    #    alt_wt% / alt_factor * 10000 = elem_ppm → elem_ppm / 10000 * factor = target_wt%
    for alt_oxide, (alt_elem, alt_factor) in _CONV_FACTORS.items():
        if alt_elem == elem and alt_oxide != oxide and alt_oxide in data:
            if isinstance(data[alt_oxide], np.ndarray):
                elem_ppm = np.nan_to_num(data[alt_oxide].copy(), nan=0.0) / alt_factor * 10000.0
                return elem_ppm / 10000.0 * factor

    return np.zeros(n)

def get_as_element_ppm(data, elem, n, preferred_oxide=None):
    # 1. Direct: element column already in ppm.
    #    Usala solo se contiene davvero dei dati: una colonna a simbolo vuota
    #    (es. 'La' tutta NaN) non deve mascherare l'ossido (es. 'La2O3' popolato).
    if elem in data and isinstance(data[elem], np.ndarray):
        col = np.nan_to_num(data[elem].copy(), nan=0.0)
        if np.any(col > 0):
            return col

    # 2. Known aliases (major elements)
    oxides = [preferred_oxide] if preferred_oxide else ELEM_TO_OXIDES.get(elem, [])

    # 3. Fallback: search _CONV_FACTORS for any oxide of this element
    #    (covers trace elements like Cu→CuO, Sr→SrO, Zr→ZrO2, etc.)
    if not oxides:
        oxides = [ox for ox, (el, _) in _CONV_FACTORS.items() if el == elem]

    for oxide in oxides:
        if oxide in data and isinstance(data[oxide], np.ndarray) and oxide in _CONV_FACTORS:
            factor = _CONV_FACTORS[oxide][1]
            return np.nan_to_num(data[oxide].copy(), nan=0.0) / factor * 10000.0

    return np.zeros(n)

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
    Merges with _BUILTIN_FACTORS (xlsx values take priority).
    Returns {oxide_name: (element_symbol, factor)}.
    """
    global _CONV_FACTORS
    # Always start from builtins so conversions work even with CSV data files
    _CONV_FACTORS = dict(_BUILTIN_FACTORS)
    if os.path.splitext(path)[1].lower() not in ('.xlsx', '.xls'):
        return dict(_CONV_FACTORS)
    try:
        import pandas as pd
        df = pd.read_excel(path, sheet_name="Fattori di conversione",
                           header=0, usecols=[0, 1, 2])
        for _, row in df.iterrows():
            elem   = str(row.iloc[0]).strip()
            oxide  = str(row.iloc[1]).strip()
            try:
                factor = float(str(row.iloc[2]).replace(',', '.'))
            except (ValueError, TypeError):
                continue
            if elem in ('nan', '') or oxide in ('nan', '') or factor <= 0:
                continue
            _CONV_FACTORS[oxide] = (elem, factor)
    except Exception:
        pass   # builtin factors remain in _CONV_FACTORS
    return dict(_CONV_FACTORS)

def load_rules(path=None):
    """Load classification rules from JSON file. Falls back to empty dict."""
    global _RULES, _RULES_PATH, _TOLERANCE_PCT
    if path is None:
        path = _RULES_PATH
    else:
        _RULES_PATH = path
    if os.path.isfile(path):
        with open(path, encoding="utf-8") as f:
            _RULES = json.load(f)
    else:
        _RULES = {}
    try:
        _TOLERANCE_PCT = float(_RULES.get("__tolerance__", 10.0))
    except (TypeError, ValueError):
        _TOLERANCE_PCT = 10.0
    return _RULES

def _get_single_val(data, elem, n):
    """Return value array for one element name: oxide → wt%, symbol → ppm."""
    if elem in _CONV_FACTORS:
        return gcol(data, elem, n)
    return gppm(data, elem, n)

def _get_constraint_val(data, element, n):
    """Return value array, handling ratio strings like 'Ce/La' or 'Sr/CaO'."""
    if "/" in element:
        num_name, den_name = element.split("/", 1)
        num = _get_single_val(data, num_name, n)
        den = _get_single_val(data, den_name, n)
        with np.errstate(divide="ignore", invalid="ignore"):
            return np.where(den > 0, num / den, np.nan)
    return _get_single_val(data, element, n)

def classify_from_rules(data, n, group_name):
    """Generic classifier: applies constraints from _RULES[group_name] in order."""
    group = _RULES.get(group_name, {})
    classifications = group.get("classifications", {})
    apply_order = group.get("apply_order", list(classifications.keys()))
    lbl = np.full(n, "Unknown", dtype=object)
    for cls_name in apply_order:
        cls_data = classifications.get(cls_name)
        if not cls_data:
            continue
        mask = np.ones(n, dtype=bool)
        for c in cls_data.get("constraints", []):
            vals = _get_constraint_val(data, c["element"], n)
            mask &= (vals >= c["min"]) & (vals <= c["max"])
        lbl[mask] = cls_name
    return lbl

def group_has_constraints(group_name):
    """True if _RULES[group_name] defines at least one constraint in any
    classification. Used to decide whether the matching Results column appears."""
    group = _RULES.get(group_name, {})
    for cls_data in group.get("classifications", {}).values():
        if cls_data and cls_data.get("constraints"):
            return True
    return False

def constraint_status(actual, lo, hi, tolerance_pct):
    """green: inside [lo,hi]. yellow: outside but within a tolerance_pct-of-
    range margin added on both sides. red: outside even that. None: no value."""
    if actual is None or (isinstance(actual, float) and np.isnan(actual)):
        return None
    if lo <= actual <= hi:
        return "green"
    margin = abs(hi - lo) * (tolerance_pct / 100.0)
    if (lo - margin) <= actual <= (hi + margin):
        return "yellow"
    return "red"

def compute_cell_status(data, n, group_name, tolerance_pct):
    """Per-sample Results-tab cell status for one classification group, plus
    the specific category that earned it — so a double-click can always open
    the right constraint set, even for a 'yellow' near miss where the sample's
    actual classify_from_rules label is 'Unknown' (no defined classification).

    Returns (status, best_cls):
    status[i]:
        'green'  — some category's constraints are ALL satisfied (matches the
                   label classify_from_rules would assign — never 'Unknown').
        'yellow' — no category fully matches, but some category's constraints
                   are all within tolerance (none actually red) — a near miss.
        'gray'   — no category comes even within tolerance on all constraints.
    best_cls[i]: name of the category that produced status[i] ('' for gray).
    """
    group = _RULES.get(group_name, {})
    classifications = group.get("classifications", {})
    rank     = np.zeros(n, dtype=np.int8)   # 0=gray, 1=yellow, 2=green
    best_cls = np.full(n, "", dtype=object)
    for cls_name, cls_data in classifications.items():
        constraints = cls_data.get("constraints", []) if cls_data else []
        if not constraints:
            continue
        cat_rank = np.full(n, 2, dtype=np.int8)   # start optimistic (green)
        for c in constraints:
            vals   = _get_constraint_val(data, c["element"], n)
            lo, hi = c["min"], c["max"]
            margin = abs(hi - lo) * (tolerance_pct / 100.0)
            green_mask  = (vals >= lo) & (vals <= hi)
            yellow_mask = (~green_mask) & (vals >= lo - margin) & (vals <= hi + margin)
            con_rank    = np.where(green_mask, 2, np.where(yellow_mask, 1, 0))
            cat_rank    = np.minimum(cat_rank, con_rank)   # worst constraint dominates the category
        improved = cat_rank > rank             # strictly better than the best category found so far
        best_cls[improved] = cls_name
        rank = np.maximum(rank, cat_rank)      # best category dominates the cell
    status = np.full(n, "gray", dtype=object)
    status[rank == 1] = "yellow"
    status[rank == 2] = "green"
    return status, best_cls

def gcol(data, name, n):
    """
    Return raw column meaning:
    - oxide names -> wt%
    - element names -> ppm
    """

    if name in _CONV_FACTORS:
        return get_as_oxide(data, name, n)

    return get_as_element_ppm(data, name, n)

def gppm(data, elem, n):
    if elem in _CONV_FACTORS:
        oxide = elem
        el, factor = _CONV_FACTORS[oxide]
        return get_as_oxide(data, oxide, n) / factor * 10000.0

    return get_as_element_ppm(data, elem, n)

def classify_glass(data, n):
    return classify_from_rules(data, n, "Recycling")

def classify_sand(data, n):
    return classify_from_rules(data, n, "Sand Provenance")

def classify_flux(data, n):
    return classify_from_rules(data, n, "Flux")

def classify_glass_detail(data, n):
    return classify_from_rules(data, n, "Classification")

def classify_colourants(data, n):
    return classify_from_rules(data, n, "Colourants")

def classify_decolourants(data, n):
    return classify_from_rules(data, n, "Decolourants and Opacifiers")

def make_classification_figure(data, n, gd, active=None, col_units=None, conv_factors=None):
    """10 diagnostic scatter plots coloured by detailed glass classification."""
    if active is None:
        active = np.ones(n, dtype=bool)
    if col_units is None:
        col_units = {}
    if conv_factors is None:
        conv_factors = _CONV_FACTORS
    _f, _v, _lbl = _make_unit_helpers(col_units, conv_factors)

    Fe2_r = gcol(data,"Fe2O3",n); Fe2 = _v(Fe2_r,"Fe2O3")
    FeO_r = gcol(data,"FeO",n);   FeO = _v(FeO_r,"FeO")
    Ti_r  = gcol(data,"TiO2",n);  Ti  = _v(Ti_r, "TiO2")
    Mn_r  = gcol(data,"MnO",n);   Mn  = _v(Mn_r, "MnO")
    Al_r  = gcol(data,"Al2O3",n); Al  = _v(Al_r, "Al2O3")
    Mg_r  = gcol(data,"MgO",n);   Mg  = _v(Mg_r, "MgO")
    V_r   = gcol(data,"V",n);     V   = _v(V_r,  "V")
    Ni_r  = gcol(data,"Ni",n);    Ni  = _v(Ni_r, "Ni")
    Sb_r  = gcol(data,"Sb",n)
    f_sb  = (conv_factors.get("Sb2O5") or (None, 1.3284))[1]
    Sb2O5 = Sb_r / 10000.0 * f_sb

    with np.errstate(divide="ignore", invalid="ignore"):
        FeAl  = np.where(Al  > 0, Fe2 / Al,  np.nan)
        FeTi  = np.where(Ti  > 0, Fe2 / Ti,  np.nan)
        MnSb  = np.where((Mn_r + Sb2O5) > 0,
                          Mn_r / (Mn_r + Sb2O5), np.nan)

    cm  = DETAIL_COLORS
    fig, axes = plt.subplots(4, 3, figsize=(15, 14), facecolor="#f8f8f8")
    fig.suptitle("Classification Diagnostic Plots", fontsize=12, fontweight="bold")

    scatter(axes[0,0], FeO, Ti,  gd, cm, _lbl("FeO","FeO"),    _lbl("TiO2","TiO₂"),  "HIMT",          active, x_col="FeO",   y_col="TiO2", x_orig=FeO_r, y_orig=Ti_r)
    scatter(axes[0,1], Fe2, Ti,  gd, cm, _lbl("Fe2O3","Fe₂O₃"),_lbl("TiO2","TiO₂"),  "HIMT / HIMTa-b",active, x_col="Fe2O3", y_col="TiO2", x_orig=Fe2_r, y_orig=Ti_r)
    scatter(axes[0,2], Mn,  Ti,  gd, cm, _lbl("MnO","MnO"),    _lbl("TiO2","TiO₂"),  "HIMT",          active, x_col="MnO",   y_col="TiO2", x_orig=Mn_r,  y_orig=Ti_r)
    scatter(axes[1,0], Fe2, V,   gd, cm, _lbl("Fe2O3","Fe₂O₃"),_lbl("V","V"),         "HIMT / Foy",    active, x_col="Fe2O3", y_col="V",    x_orig=Fe2_r, y_orig=V_r)
    scatter(axes[1,1], Fe2, Ni,  gd, cm, _lbl("Fe2O3","Fe₂O₃"),_lbl("Ni","Ni"),       "HIMT / Foy",    active, x_col="Fe2O3", y_col="Ni",   x_orig=Fe2_r, y_orig=Ni_r)
    scatter(axes[1,2], FeAl,FeTi,gd, cm, "Fe₂O₃/Al₂O₃",       "Fe₂O₃/TiO₂",         "HIMT / Foy",    active)
    scatter(axes[2,0], Mg,  FeO, gd, cm, _lbl("MgO","MgO"),    _lbl("FeO","FeO"),     "Roman Sb",      active, x_col="MgO",   y_col="FeO",  x_orig=Mg_r,  y_orig=FeO_r)
    scatter(axes[2,1], Al,  FeO, gd, cm, _lbl("Al2O3","Al₂O₃"),_lbl("FeO","FeO"),     "Roman Sb",      active, x_col="Al2O3", y_col="FeO",  x_orig=Al_r,  y_orig=FeO_r)
    scatter(axes[2,2], Mn,  FeO, gd, cm, _lbl("MnO","MnO"),    _lbl("FeO","FeO"),     "Roman Sb",      active, x_col="MnO",   y_col="FeO",  x_orig=Mn_r,  y_orig=FeO_r)
    scatter(axes[3,0], Al,  MnSb,gd, cm, _lbl("Al2O3","Al₂O₃"),"MnO/(MnO+Sb₂O₅)",   "Roman Mn/Sb",   active, x_col="Al2O3", x_orig=Al_r)

    axes[3,1].axis("off"); axes[3,2].axis("off")
    excl = (~active).sum()
    if excl:
        axes[3,1].text(0.5,0.5,f"{excl} sample{'s' if excl>1 else ''}\nexcluded",
                       ha="center",va="center",fontsize=11,color="#888",
                       transform=axes[3,1].transAxes)
    fig.tight_layout(rect=[0, 0, 1, 0.95])
    fig.subplots_adjust(bottom=0.06, hspace=0.55)
    _fig_legend(fig, DETAIL_COLORS, gd[active])
    return fig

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
    ax.xaxis.set_major_formatter(_ENG_FORMATTER)
    ax.yaxis.set_major_formatter(_ENG_FORMATTER)
    ax.grid(True, ls="--", alpha=0.35, lw=0.5)
    # No per-subplot legend — each figure has a single figure-level legend

def _fig_legend(fig, cmap, active_labels):
    """Single figure-level legend showing categories present in the active data."""
    present = set(active_labels)
    handles = [mpatches.Patch(color=c, label=n)
               for n, c in cmap.items() if n in present]
    if handles:
        fig.legend(handles=handles, loc="lower right",
                   fontsize=8, framealpha=0.85, markerscale=0.9,
                   bbox_to_anchor=(0.99, 0.01))

def _clone_axes_content(src_ax, dst_ax):
    """Deep-copy the visible artists of one Axes into a fresh, independent
    Axes (used to pop a single subplot out into its own floating window).
    Handles scatter points (with picking metadata), plain lines/markers
    (REE mean lines), ternary-frame polygons/lines/text, titles and labels.
    """
    skip_texts = {src_ax.title,
                  getattr(src_ax, "_left_title", None),
                  getattr(src_ax, "_right_title", None)}

    for child in src_ax.get_children():
        if isinstance(child, PathCollection):
            offsets = np.asarray(child.get_offsets())
            if offsets.size == 0:
                continue
            fc = child.get_facecolor()
            ec = child.get_edgecolor()
            sizes = child.get_sizes()
            lws   = child.get_linewidths()
            sc = dst_ax.scatter(
                offsets[:, 0], offsets[:, 1],
                c=fc if len(fc) else None,
                edgecolors=ec if len(ec) else "k",
                s=sizes if len(sizes) else 60,
                linewidths=lws if len(lws) else 0.4,
                alpha=child.get_alpha(),
                zorder=child.get_zorder(),
                label=child.get_label(),
                picker=6,
            )
            if hasattr(child, "_sample_indices"):
                sc._sample_indices = np.array(child._sample_indices, copy=True)
        elif isinstance(child, Line2D):
            dst_ax.add_line(Line2D(
                child.get_xdata(), child.get_ydata(),
                color=child.get_color(), linewidth=child.get_linewidth(),
                linestyle=child.get_linestyle(), marker=child.get_marker(),
                markersize=child.get_markersize(),
                markerfacecolor=child.get_markerfacecolor(),
                markeredgecolor=child.get_markeredgecolor(),
                alpha=child.get_alpha(), zorder=child.get_zorder(),
                label=child.get_label(),
            ))
        elif isinstance(child, mpatches.Polygon):
            dst_ax.add_patch(mpatches.Polygon(
                child.get_xy(), closed=True,
                fill=child.get_fill(),
                facecolor=child.get_facecolor(), edgecolor=child.get_edgecolor(),
                linewidth=child.get_linewidth(), alpha=child.get_alpha(),
                zorder=child.get_zorder(),
            ))
        elif isinstance(child, Text) and child not in skip_texts:
            txt = child.get_text()
            if not txt:
                continue
            on_axes = (child.get_transform() == src_ax.transAxes)
            x, y = child.get_position()
            dst_ax.text(
                x, y, txt,
                transform=(dst_ax.transAxes if on_axes else dst_ax.transData),
                ha=child.get_ha(), va=child.get_va(),
                fontsize=max(child.get_fontsize(), 8),
                color=child.get_color(),
                fontweight=child.get_fontweight(),
                zorder=child.get_zorder(),
            )

    is_ternary = not getattr(src_ax, "axison", True)
    if is_ternary:
        dst_ax.set_aspect("equal")
        dst_ax.axis("off")
    else:
        dst_ax.set_xlabel(src_ax.get_xlabel(), fontsize=10)
        dst_ax.set_ylabel(src_ax.get_ylabel(), fontsize=10)
        dst_ax.grid(True, ls="--", alpha=0.35, lw=0.5)
        dst_ax.xaxis.set_major_formatter(_ENG_FORMATTER)
        dst_ax.yaxis.set_major_formatter(_ENG_FORMATTER)

    dst_ax.set_title(src_ax.get_title(), fontsize=12, fontweight="bold")
    dst_ax.set_xlim(src_ax.get_xlim())
    dst_ax.set_ylim(src_ax.get_ylim())

    handles, labels = dst_ax.get_legend_handles_labels()
    seen, uniq_h, uniq_l = set(), [], []
    for h, l in zip(handles, labels):
        if l and not l.startswith("_") and l not in seen and l != "·":
            seen.add(l); uniq_h.append(h); uniq_l.append(l)
    if uniq_h:
        dst_ax.legend(uniq_h, uniq_l, fontsize=9, framealpha=0.85, loc="best")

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
    ax.text(-.07,-.06,la, ha="center",va="top",   fontsize=7,fontweight="bold")
    ax.text(1.07,-.06,lb, ha="center",va="top",   fontsize=7,fontweight="bold")
    ax.text(.50,H+.07,lc, ha="center",va="bottom",fontsize=7,fontweight="bold")
    ax.set_xlim(-.28,1.28); ax.set_ylim(-.20,H+.26)

def ternary_scatter(ax, a, b, c, labels, cmap, la, lb, lc, title, active=None):
    if active is None:
        active = np.ones(len(a), dtype=bool)
    _draw_ternary_frame(ax, la, lb, lc)
    ax.set_title(title, fontsize=9, fontweight="bold", pad=6)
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
    # No per-subplot legend — figure-level legend is added by the figure builder

# ── figure builders ───────────────────────────────────────────────────────────

def convert_values(values, source_col, state, conv_factors):
    """
    Convert values for plot/raw-data display.

    source_col:
        original oxide column, e.g. CaO, MnO, MnO2, Fe2O3

    state:
        False -> original oxide wt%
        True  -> element ppm
        str   -> target oxide wt%
    """
    if values is None or source_col is None:
        return values

    if not state:
        return values.copy()

    if source_col not in conv_factors:
        return values.copy()

    # oxide wt% -> element ppm
    factor_src = conv_factors[source_col][1]
    ppm = values / factor_src * 10000.0

    # oxide wt% -> element ppm
    if state is True:
        return ppm

    # oxide wt% -> other oxide wt%
    if isinstance(state, str) and state in conv_factors:
        factor_dst = conv_factors[state][1]
        return ppm / 10000.0 * factor_dst

    return values.copy()


def _elem_oxide_factor(col, conv_factors):
    """Return (oxide_name, factor) for an element-symbol column, or (None, None)."""
    for ox, (el, f) in conv_factors.items():
        if el == col:
            return ox, f
    return None, None

def _col_default_state(col, conv_factors):
    """Element-symbol columns default to ppm (True); oxide columns default to wt% (False)."""
    if col in conv_factors:
        return False   # oxide name → wt% default
    _, f = _elem_oxide_factor(col, conv_factors)
    return True if f else False   # element symbol → ppm default

def _make_unit_helpers(col_units, conv_factors):
    def _f(col):
        """Scale factor from raw value to display unit.

        Oxide columns (e.g. MgO, MnO)  : raw = oxide wt%
          True  → ppm   : ppm  = wt%  / factor * 10000
          str   → alt wt%: wt%₂ = wt%₁ * (factor₂/factor₁)
          False → wt% as-is

        Element columns (e.g. Cu, Sr)   : raw = element ppm  (gcol returns ppm)
          True  → ppm   : factor = 1.0   (raw is already ppm)
          str   → wt%   : wt% = ppm * factor / 10000
          False → ppm as-is
        """
        state = col_units.get(col)
        if state is None:
            state = _col_default_state(col, conv_factors)
        if not state:
            return 1.0
        if col in conv_factors:
            # ── oxide column: raw = oxide wt% ──────────────────────────────
            if state is True:
                return 10000.0 / conv_factors[col][1]   # wt% → ppm
            f0 = conv_factors[col][1]
            f1 = conv_factors.get(state, (None, f0))[1]
            return f1 / f0                               # wt%₁ → wt%₂
        else:
            # ── element column: raw = element ppm (gcol already converts) ──
            if state is True:
                return 1.0                               # ppm as-is
            if isinstance(state, str):
                _, f_elem = _elem_oxide_factor(col, conv_factors)
                f_dst = conv_factors.get(state, (None, f_elem or 1.0))[1]
                return f_dst / 10000.0                   # ppm → oxide wt%
            return 1.0

    def _v(values, col):
        """Apply _f to an array of raw data values."""
        if values is None:
            return values
        return values * _f(col)

    def _lbl(col, pretty):
        state = col_units.get(col)
        if state is None:
            state = _col_default_state(col, conv_factors)
        if not state:
            return pretty
        if state is True:
            if col in conv_factors:
                return conv_factors[col][0]   # "MgO" → "Mg"
            return pretty   # "Co" stays "Co" (already element symbol)
        return _prettify(state)   # alt oxide name

    return _f, _v, _lbl

def make_flux_figure(data, n, fl, active=None, col_units=None, conv_factors=None):
    """fl = classify_flux labels (Plant ash / Natron / Mixed alkali / Unknown)."""
    if active is None:
        active = np.ones(n, dtype=bool)
    if col_units is None:
        col_units = {}
    if conv_factors is None:
        conv_factors = _CONV_FACTORS
    gl = fl   # alias — body uses 'gl' throughout
    _f, _v, _lbl = _make_unit_helpers(col_units, conv_factors)
    def _title(x_col, y_col, base_x, base_y):
        x = _lbl(x_col, base_x) if x_col else base_x
        y = _lbl(y_col, base_y) if y_col else base_y
        return f"{x} vs {y}"
    Na2O_r = gcol(data,"Na2O",n); K2O_r  = gcol(data,"K2O",n)
    MgO_r  = gcol(data,"MgO",n);  CaO_r  = gcol(data,"CaO",n)
    P2O5_r = gcol(data,"P2O5",n); SiO2_r = gcol(data,"SiO2",n)
    Na2O = _v(Na2O_r, "Na2O"); K2O  = _v(K2O_r,  "K2O")
    MgO  = _v(MgO_r,  "MgO");  CaO  = _v(CaO_r,  "CaO")
    P2O5 = _v(P2O5_r, "P2O5"); SiO2 = _v(SiO2_r, "SiO2")
    Sr   = gppm(data,"Sr",n)
    with np.errstate(divide="ignore", invalid="ignore"):
        SrCa = np.where(CaO_r > 0, Sr / CaO_r, np.nan)
    fig, axes = plt.subplots(4, 3, figsize=(15, 14), facecolor="#f8f8f8")
    fig.suptitle("Flux Plots — Glass Provenance", fontsize=12, fontweight="bold")
    cm = FLUX_COLORS
    # (0,0) MgO vs K2O — Plant ash / natron / mixed alkali
    scatter(axes[0,0], MgO, K2O, gl, cm,
            _lbl("MgO","MgO"), _lbl("K2O","K₂O"),
            "Plant ash / natron / mixed alkali", active,
            x_col="MgO", y_col="K2O", x_orig=MgO_r, y_orig=K2O_r)
    # (0,1) K2O vs MgO — Flux (NEW)
    scatter(axes[0,1], K2O, MgO, gl, cm,
            _lbl("K2O","K₂O"), _lbl("MgO","MgO"),
            "Flux", active,
            x_col="K2O", y_col="MgO", x_orig=K2O_r, y_orig=MgO_r)
    # (0,2) Na2O vs CaO — Soda glass (NEW)
    scatter(axes[0,2], Na2O, CaO, gl, cm,
            _lbl("Na2O","Na₂O"), _lbl("CaO","CaO"),
            "Soda glass", active,
            x_col="Na2O", y_col="CaO", x_orig=Na2O_r, y_orig=CaO_r)
    # (1,0) MgO vs P2O5 — Organic material (NEW)
    scatter(axes[1,0], MgO, P2O5, gl, cm,
            _lbl("MgO","MgO"), _lbl("P2O5","P₂O₅"),
            "Organic material", active,
            x_col="MgO", y_col="P2O5", x_orig=MgO_r, y_orig=P2O5_r)
    # (1,1) MgO vs Sr/CaO — Flux and mixed (NEW)
    scatter(axes[1,1], MgO, SrCa, gl, cm,
            _lbl("MgO","MgO"), "Sr/CaO",
            "Flux and mixed", active,
            x_col="MgO", y_col=None, x_orig=MgO_r, y_orig=None)
    # (1,2) SiO2 vs Na2O — Purity and flux (NEW)
    scatter(axes[1,2], SiO2, Na2O, gl, cm,
            _lbl("SiO2","SiO₂"), _lbl("Na2O","Na₂O"),
            "Purity and flux", active,
            x_col="SiO2", y_col="Na2O", x_orig=SiO2_r, y_orig=Na2O_r)
    # (2,0) Na2O vs K2O
    scatter(axes[2,0], Na2O, K2O, gl, cm,
            _lbl("Na2O","Na₂O"), _lbl("K2O","K₂O"),
            _title("Na2O","K2O","Na₂O","K₂O"), active,
            x_col="Na2O", y_col="K2O", x_orig=Na2O_r, y_orig=K2O_r)
    # (2,1) Na2O vs Na2O+K2O
    scatter(axes[2,1], Na2O, Na2O+K2O, gl, cm,
            _lbl("Na2O","Na₂O"), "Na₂O+K₂O",
            f"{_lbl('Na2O','Na₂O')} vs {_lbl('Na2O','Na₂O')} + {_lbl('K2O','K₂O')}", active,
            x_col="Na2O", y_col=None, x_orig=Na2O_r, y_orig=None)
    # (2,2) K2O vs P2O5
    scatter(axes[2,2], K2O, P2O5, gl, cm,
            _lbl("K2O","K₂O"), _lbl("P2O5","P₂O₅"),
            _title("K2O","P2O5","K₂O","P₂O₅"), active,
            x_col="K2O", y_col="P2O5", x_orig=K2O_r, y_orig=P2O5_r)
    # (3,0) Ternary Na2O-CaO-K2O+MgO
    ternary_scatter(axes[3,0], Na2O, CaO, K2O+MgO, gl, cm,
                    "Na₂O", "CaO", "K₂O+MgO", "Na₂O – CaO – K₂O+MgO", active)
    # (3,1) empty with excluded count
    axes[3,1].axis("off")
    excl_count = (~active).sum()
    if excl_count:
        axes[3,1].text(0.5, 0.5,
                       f"{excl_count} sample{'s' if excl_count>1 else ''}\nexcluded",
                       ha="center", va="center", fontsize=11,
                       color="#888", transform=axes[3,1].transAxes)
    # (3,2) empty
    axes[3,2].axis("off")
    fig.tight_layout(rect=[0, 0, 1, .96], h_pad=5.5)
    _fig_legend(fig, FLUX_COLORS, gl[active])
    return fig

def make_sand_figure(data, n, sl, active=None, col_units=None, conv_factors=None):
    if active is None:
        active = np.ones(n, dtype=bool)
    if col_units is None:
        col_units = {}
    if conv_factors is None:
        conv_factors = _CONV_FACTORS
    _f, _v, _lbl = _make_unit_helpers(col_units, conv_factors)
    Al_r = gcol(data,"Al2O3",n); Ti_r = gcol(data,"TiO2",n)
    Si_r = gcol(data,"SiO2",n);  Fe_r = gcol(data,"Fe2O3",n)
    Ca_r = gcol(data,"CaO",n);   Mg_r = gcol(data,"MgO",n)
    Mn_r = gcol(data,"MnO",n)
    Al = _v(Al_r, "Al2O3"); Ti = _v(Ti_r, "TiO2")
    Si = _v(Si_r, "SiO2");  Fe = _v(Fe_r, "Fe2O3")
    Ca = _v(Ca_r, "CaO");   Mg = _v(Mg_r, "MgO")
    # Trace elements: gcol returns raw wt%, _v applies ppm default
    Sr_r = gcol(data,"Sr",n); Zr_r  = gcol(data,"Zr",n)
    Ba_r = gcol(data,"Ba",n); Ce_r  = gcol(data,"Ce",n)
    La_r = gcol(data,"La",n); Ti_r2 = gcol(data,"Ti",n)
    Sr = _v(Sr_r,"Sr"); Zr = _v(Zr_r,"Zr")
    Ba = _v(Ba_r,"Ba"); Ce = _v(Ce_r,"Ce")
    La = _v(La_r,"La"); Ti_ppm = _v(Ti_r2,"Ti")
    with np.errstate(divide="ignore", invalid="ignore"):
        SrCa = np.where(Ca_r > 0, Sr / Ca_r,        np.nan)   # ppm / wt%
        CeLa = np.where(La   > 0, Ce / La,           np.nan)   # ppm / ppm
        ZrSi = np.where(Si_r > 0, Zr / Si_r,         np.nan)   # ppm / wt%
        AlSi = np.where(Si   > 0, Al / Si,            np.nan)   # wt% / wt%
        TiAl = np.where(Al   > 0, Ti / Al,            np.nan)   # wt% / wt%
        MgFe = np.where(Fe   > 0, (Mg / Fe)*0.1,     np.nan)
    fig, axes = plt.subplots(3, 5, figsize=(20, 10), facecolor="#f8f8f8")
    fig.suptitle("Sand Provenance Plots", fontsize=12, fontweight="bold")
    cm = SAND_COLORS
    # Row 0
    scatter(axes[0,0], Al, Ca, sl, cm,
            _lbl("Al2O3","Al₂O₃"), _lbl("CaO","CaO"),
            "Levantine sand", active,
            x_col="Al2O3", y_col="CaO", x_orig=Al_r, y_orig=Ca_r)
    scatter(axes[0,1], Ca, Al, sl, cm,
            _lbl("CaO","CaO"), _lbl("Al2O3","Al₂O₃"),
            "Coastal sand", active,
            x_col="CaO", y_col="Al2O3", x_orig=Ca_r, y_orig=Al_r)
    scatter(axes[0,2], Al, Ti, sl, cm,
            _lbl("Al2O3","Al₂O₃"), _lbl("TiO2","TiO₂"),
            "Egypt vs Levant", active,
            x_col="Al2O3", y_col="TiO2", x_orig=Al_r, y_orig=Ti_r)
    scatter(axes[0,3], Al, Fe, sl, cm,
            _lbl("Al2O3","Al₂O₃"), _lbl("Fe2O3","Fe₂O₃"),
            "Minerals", active,
            x_col="Al2O3", y_col="Fe2O3", x_orig=Al_r, y_orig=Fe_r)
    scatter(axes[0,4], Zr, Ti, sl, cm,
            _lbl("Zr","Zr"), _lbl("TiO2","TiO₂"),
            "Coastal/inland sand", active,
            x_col="Zr", y_col="TiO2", x_orig=Zr_r, y_orig=Ti_r)
    # Row 1
    scatter(axes[1,0], Ti_ppm, Zr, sl, cm,
            _lbl("Ti","Ti"), _lbl("Zr","Zr"),
            "Provenance sand", active,
            x_col="Ti", y_col="Zr", x_orig=Ti_r2, y_orig=Zr_r)
    scatter(axes[1,1], Sr, Zr, sl, cm,
            _lbl("Sr","Sr"), _lbl("Zr","Zr"),
            "Coastal/inland sand", active,
            x_col="Sr", y_col="Zr", x_orig=Sr_r, y_orig=Zr_r)
    scatter(axes[1,2], Sr, Ba, sl, cm,
            _lbl("Sr","Sr"), _lbl("Ba","Ba"),
            "Minerals", active,
            x_col="Sr", y_col="Ba", x_orig=Sr_r, y_orig=Ba_r)
    scatter(axes[1,3], Zr, Ba, sl, cm,
            _lbl("Zr","Zr"), _lbl("Ba","Ba"),
            "Minerals", active,
            x_col="Zr", y_col="Ba", x_orig=Zr_r, y_orig=Ba_r)
    scatter(axes[1,4], ZrSi, CeLa, sl, cm,
            f"Zr(ppm)/{_lbl('SiO2','SiO₂')}", "Ce/La",
            "Levant vs Egypt", active)
    # Row 2
    scatter(axes[2,0], ZrSi, SrCa, sl, cm,
            f"Zr(ppm)/{_lbl('SiO2','SiO₂')}", f"Sr/CaO ({_lbl('CaO','CaO')})",
            "Coastal sand", active)
    scatter(axes[2,1], AlSi, TiAl, sl, cm,
            f"{_lbl('Al2O3','Al₂O₃')}/{_lbl('SiO2','SiO₂')}",
            f"{_lbl('TiO2','TiO₂')}/{_lbl('Al2O3','Al₂O₃')}",
            "HIMT / Levant / Egypt", active)
    scatter(axes[2,2], Sr, Ca, sl, cm,
            "Sr (ppm)", _lbl("CaO","CaO"),
            "Sr vs CaO", active,
            x_col=None, y_col="CaO", x_orig=None, y_orig=Ca_r)
    scatter(axes[2,3], _v(Mn_r, "MnO"), SrCa, sl, cm,
            _lbl("MnO","MnO"), f"Sr/CaO ({_lbl('CaO','CaO')})",
            "MnO vs Sr/CaO", active,
            x_col="MnO", y_col=None, x_orig=Mn_r, y_orig=None)
    ternary_scatter(axes[2,4], MgFe, TiAl, AlSi, sl, cm,
                    "Mg/Fe×0.1", "Ti/Al", "Al/Si",
                    "Mg/Fe×0.1 – Ti/Al – Al/Si", active)
    # Legenda nel margine destro fuori dalla griglia (rect lascia spazio a destra)
    excl_count = (~active).sum()
    if excl_count:
        fig.text(0.995, 0.01,
                 f"{excl_count} sample{'s' if excl_count>1 else ''} excluded",
                 ha="right", va="bottom", fontsize=8, color="#888")
    fig.tight_layout(rect=[0, 0, 0.87, .96], h_pad=3.5)
    _fig_legend(fig, SAND_COLORS, sl[active])
    return fig

def make_colourants_figure(data, n, _gl, active=None, col_units=None, conv_factors=None):
    if active is None:
        active = np.ones(n, dtype=bool)
    if col_units is None:
        col_units = {}
    if conv_factors is None:
        conv_factors = _CONV_FACTORS
    _f, _v, _lbl = _make_unit_helpers(col_units, conv_factors)
    Co_r = gcol(data,"Co",n);  Cu_r = gcol(data,"Cu",n)
    Ba_r = gcol(data,"Ba",n);  Sr_r = gcol(data,"Sr",n)
    Fe_r = gcol(data,"Fe2O3",n)
    Mn_r = gcol(data,"MnO",n)
    Co = _v(Co_r,"Co"); Cu = _v(Cu_r,"Cu")
    Ba = _v(Ba_r,"Ba"); Sr = _v(Sr_r,"Sr")
    Fe = _v(Fe_r,"Fe2O3"); Mn = _v(Mn_r,"MnO")
    # No classification for this tab — single neutral colour
    lbl = np.full(n, "·", dtype=object)
    cm  = {"·": "#7c6af7"}
    fig, axes = plt.subplots(2, 3, figsize=(15, 9), facecolor="#f8f8f8")
    fig.suptitle("Colourants", fontsize=12, fontweight="bold")
    scatter(axes[0,0], Co, Cu, lbl, cm,
            _lbl("Co","Co"), _lbl("Cu","Cu"), "Colour", active,
            x_col="Co", y_col="Cu", x_orig=Co_r, y_orig=Cu_r)
    scatter(axes[0,1], Cu, Fe, lbl, cm,
            _lbl("Cu","Cu"), _lbl("Fe2O3","Fe₂O₃"), "Verde/blu", active,
            x_col="Cu", y_col="Fe2O3", x_orig=Cu_r, y_orig=Fe_r)
    scatter(axes[0,2], Ba, Mn, lbl, cm,
            _lbl("Ba","Ba"), _lbl("MnO","MnO"), "Colour", active,
            x_col="Ba", y_col="MnO", x_orig=Ba_r, y_orig=Mn_r)
    scatter(axes[1,0], Sr, Mn, lbl, cm,
            _lbl("Sr","Sr"), _lbl("MnO","MnO"), "Colour", active,
            x_col="Sr", y_col="MnO", x_orig=Sr_r, y_orig=Mn_r)
    axes[1,1].axis("off")
    axes[1,2].axis("off")
    excl_count = (~active).sum()
    if excl_count:
        axes[1,1].text(0.5, 0.5,
                       f"{excl_count} sample{'s' if excl_count>1 else ''}\nexcluded",
                       ha="center", va="center", fontsize=11,
                       color="#888", transform=axes[1,1].transAxes)
    fig.tight_layout(rect=[0, 0, 1, .96], h_pad=3.5)
    return fig


def make_recycling_figure(data, n, gl, active=None, col_units=None, conv_factors=None):
    if active is None:
        active = np.ones(n, dtype=bool)
    if col_units is None:
        col_units = {}
    if conv_factors is None:
        conv_factors = _CONV_FACTORS
    _f, _v, _lbl = _make_unit_helpers(col_units, conv_factors)
    K2O_r  = gcol(data,"K2O",n);   P2O5_r = gcol(data,"P2O5",n)
    FeO_r  = gcol(data,"FeO",n)
    Sn_r = gcol(data,"Sn",n); Pb_r = gcol(data,"Pb",n)
    Cu_r = gcol(data,"Cu",n); Zn_r = gcol(data,"Zn",n)
    Sn = _v(Sn_r,"Sn"); Pb = _v(Pb_r,"Pb")
    Cu = _v(Cu_r,"Cu"); Zn = _v(Zn_r,"Zn")
    MnO = gcol(data,"MnO",n)
    Sb_r = gcol(data,"Sb",n)
    f_sb = (conv_factors.get("Sb2O5") or (None, 1.3284))[1]
    Sb2O5 = Sb_r / 10000.0 * f_sb   # raw wt% → Sb₂O₅ wt% for MnSb ratio
    with np.errstate(divide="ignore", invalid="ignore"):
        MnSb = np.where((MnO + Sb2O5) > 0, MnO / (MnO + Sb2O5), np.nan)
    K2O  = _v(K2O_r,  "K2O")
    P2O5 = _v(P2O5_r, "P2O5")
    FeO  = _v(FeO_r,  "FeO")
    fig, axes = plt.subplots(3, 3, figsize=(15, 12), facecolor="#f8f8f8")
    fig.suptitle("Recycling", fontsize=12, fontweight="bold")
    cm = GLASS_COLORS
    scatter(axes[0,0], K2O, P2O5, gl, cm,
            _lbl("K2O","K₂O"), _lbl("P2O5","P₂O₅"), "Recycling", active,
            x_col="K2O", y_col="P2O5", x_orig=K2O_r, y_orig=P2O5_r)
    scatter(axes[0,1], Sn, Pb, gl, cm,
            _lbl("Sn","Sn"), _lbl("Pb","Pb"), "Recycling", active,
            x_col="Sn", y_col="Pb", x_orig=Sn_r, y_orig=Pb_r)
    scatter(axes[0,2], Cu, Pb, gl, cm,
            _lbl("Cu","Cu"), _lbl("Pb","Pb"), "Recycling", active,
            x_col="Cu", y_col="Pb", x_orig=Cu_r, y_orig=Pb_r)
    scatter(axes[1,0], K2O, MnSb, gl, cm,
            _lbl("K2O","K₂O"), "MnO/(MnO+Sb₂O₅)", "Recycling", active,
            x_col="K2O", x_orig=K2O_r)
    scatter(axes[1,1], P2O5, MnSb, gl, cm,
            _lbl("P2O5","P₂O₅"), "MnO/(MnO+Sb₂O₅)", "Recycling", active,
            x_col="P2O5", x_orig=P2O5_r)
    scatter(axes[1,2], FeO, MnSb, gl, cm,
            _lbl("FeO","FeO"), "MnO/(MnO+Sb₂O₅)", "Recycling", active,
            x_col="FeO", x_orig=FeO_r)
    scatter(axes[2,0], Cu, Zn, gl, cm,
            _lbl("Cu","Cu"), _lbl("Zn","Zn"), "Recycling", active,
            x_col="Cu", y_col="Zn", x_orig=Cu_r, y_orig=Zn_r)
    scatter(axes[2,1], Zn, Pb, gl, cm,
            _lbl("Zn","Zn"), _lbl("Pb","Pb"), "Recycling", active,
            x_col="Zn", y_col="Pb", x_orig=Zn_r, y_orig=Pb_r)
    axes[2,2].axis("off")
    excl_count = (~active).sum()
    if excl_count:
        axes[2,2].text(0.5, 0.5,
                       f"{excl_count} sample{'s' if excl_count>1 else ''}\nexcluded",
                       ha="center", va="center", fontsize=11,
                       color="#888", transform=axes[2,2].transAxes)
    fig.tight_layout(rect=[0, 0, 1, 0.95])
    fig.subplots_adjust(bottom=0.07, hspace=0.50)
    _fig_legend(fig, GLASS_COLORS, gl[active])
    return fig


# ── Upper Continental Crust (UCC) normalization values ────────────────────────
# Dal "Grafico Rare Earth Elements (REE)": il valore UCC-normalizzato (adimensionale)
# si ottiene dividendo l'elemento (ppm) per questi fattori (UCC ppm).
# Ordine standard La → Lu sull'asse x.
_UCC = {
    "La":31.0, "Ce":63.0, "Pr":7.1, "Nd":27.0, "Sm":4.7, "Eu":1.0, "Gd":4.0,
    "Tb":0.7,  "Dy":3.9,  "Ho":0.83, "Er":2.3, "Tm":0.3, "Yb":1.96, "Lu":0.31,
}
_REE_ORDER = ["La","Ce","Pr","Nd","Sm","Eu","Gd","Tb","Dy","Ho","Er","Tm","Yb","Lu"]

def make_decolourants_figure(data, n, _gl, active=None, col_units=None, conv_factors=None):
    if active is None:
        active = np.ones(n, dtype=bool)
    if col_units is None:
        col_units = {}
    if conv_factors is None:
        conv_factors = _CONV_FACTORS
    _f, _v, _lbl = _make_unit_helpers(col_units, conv_factors)
    MnO_r = gcol(data, "MnO",   n); MnO = _v(MnO_r, "MnO")
    Fe_r  = gcol(data, "Fe2O3", n); Fe  = _v(Fe_r,  "Fe2O3")
    CaO_r = gcol(data, "CaO",   n); CaO = _v(CaO_r, "CaO")
    Sb  = gppm(data, "Sb", n)
    Ba  = gppm(data, "Ba", n)
    # No classification for this tab — single neutral colour
    lbl = np.full(n, "·", dtype=object)
    cm  = {"·": "#7c6af7"}
    fig, axes = plt.subplots(2, 3, figsize=(15, 9), facecolor="#f8f8f8")
    fig.suptitle("Decolourants and Opacifiers", fontsize=12, fontweight="bold")
    scatter(axes[0,0], MnO, Sb,  lbl, cm, _lbl("MnO","MnO"),    "Sb (ppm)",            f"{_lbl('MnO','MnO')} vs Sb — Decolourant",      active,
            x_col="MnO",   x_orig=MnO_r)
    scatter(axes[0,1], Sb,  CaO, lbl, cm, "Sb (ppm)",           _lbl("CaO","CaO"),     f"Sb vs {_lbl('CaO','CaO')} — Opacifier",        active,
            y_col="CaO",   y_orig=CaO_r)
    scatter(axes[0,2], MnO, Fe,  lbl, cm, _lbl("MnO","MnO"),    _lbl("Fe2O3","Fe₂O₃"), f"{_lbl('MnO','MnO')} vs {_lbl('Fe2O3','Fe₂O₃')} — Decolourant", active,
            x_col="MnO",   y_col="Fe2O3", x_orig=MnO_r, y_orig=Fe_r)
    scatter(axes[1,0], Sb,  Fe,  lbl, cm, "Sb (ppm)",           _lbl("Fe2O3","Fe₂O₃"), f"Sb vs {_lbl('Fe2O3','Fe₂O₃')} — Decolourant",  active,
            y_col="Fe2O3", y_orig=Fe_r)
    scatter(axes[1,1], MnO, Ba,  lbl, cm, _lbl("MnO","MnO"),    "Ba (ppm)",            f"{_lbl('MnO','MnO')} vs Ba — Mn minerals",      active,
            x_col="MnO",   x_orig=MnO_r)
    axes[1,2].axis("off")
    excl_count = (~active).sum()
    if excl_count:
        axes[1,2].text(0.5, 0.5,
                       f"{excl_count} sample{'s' if excl_count>1 else ''}\nexcluded",
                       ha="center", va="center", fontsize=11,
                       color="#888", transform=axes[1,2].transAxes)
    fig.tight_layout(rect=[0, 0, 1, .96], h_pad=3.5)
    return fig


def make_ree_figure(data, n, gl, active=None):
    """REE diagram normalizzato all'Upper Continental Crust (UCC).

    Asse x : La, Ce, Pr, Nd, Sm, Eu, Gd, Tb, Dy, Ho, Er, Tm, Yb, Lu
    Asse y : valori UCC-normalizzati (adimensionali) = elemento(ppm) / UCC(ppm)

    I campioni sono rappresentati in due modi:
      • pannello b → media dei valori per gruppo (classificazione)
      • pannello c → campioni singoli
    """
    if active is None:
        active = np.ones(n, dtype=bool)

    # ppm per ogni elemento via gppm (gestisce sia simboli sia ossidi; mancanti → 0)
    ree_ppm = {el: gppm(data, el, n) for el in _REE_ORDER}
    present = [el for el in _REE_ORDER if np.any(ree_ppm[el] > 0)]

    fig, axes = plt.subplots(1, 2, figsize=(14, 6), facecolor="#f8f8f8")
    fig.suptitle("Rare Earth Elements (REE) — UCC normalised",
                 fontsize=12, fontweight="bold")
    ax_b, ax_c = axes

    if not present:
        for ax in axes:
            ax.text(0.5, 0.5, "No REE data available\n(La, Ce, … not in dataset)",
                    ha="center", va="center", transform=ax.transAxes,
                    fontsize=11, color="#888")
            ax.axis("off")
        fig.tight_layout(rect=[0, 0, 1, .96])
        return fig

    xs = list(range(len(present)))

    # Matrice UCC-normalizzata: righe = campioni, colonne = elementi presenti.
    # Solo i valori misurati (> 0) sono validi; gli altri → NaN così non vengono tracciati.
    norm = np.full((n, len(present)), np.nan)
    for j, el in enumerate(present):
        col = ree_ppm[el]
        with np.errstate(invalid="ignore"):
            vals = col / _UCC[el]
        vals[~(col > 0)] = np.nan
        norm[:, j] = vals

    cm     = GLASS_COLORS
    labels = gl

    # ── pannello b: medie per gruppo ──────────────────────────────────────────
    for lb in [g for g in cm if g in set(labels[active])]:
        m = (labels == lb) & active
        if not m.any():
            continue
        with np.errstate(invalid="ignore"):
            mean = np.nanmean(norm[m], axis=0)
        if np.all(np.isnan(mean)):
            continue
        ax_b.plot(xs, mean, marker="o", ms=4, lw=1.4,
                  color=cm.get(lb, "#777"), label=lb)
    ax_b.set_title("b — media per gruppo", fontsize=9, fontweight="bold")

    # ── pannello c: campioni singoli ──────────────────────────────────────────
    for i in np.where(active)[0]:
        row = norm[i]
        if np.all(np.isnan(row)):
            continue
        ax_c.plot(xs, row, marker="o", ms=2.5, lw=0.7, alpha=0.55,
                  color=cm.get(labels[i], "#777"))
    ax_c.set_title("c — campioni singoli", fontsize=9, fontweight="bold")

    for ax in axes:
        ax.set_xticks(xs)
        ax.set_xticklabels(present, fontsize=7)
        ax.set_xlabel("REE", fontsize=8)
        ax.set_ylabel("UCC normalised values (arb. units)", fontsize=8)
        ax.grid(True, ls="--", alpha=0.35, lw=0.5)

    excl = (~active).sum()
    if excl:
        fig.text(0.995, 0.01,
                 f"{excl} sample{'s' if excl > 1 else ''} excluded",
                 ha="right", va="bottom", fontsize=8, color="#888")

    _fig_legend(fig, cm, labels[active])
    fig.tight_layout(rect=[0, 0, 1, .96])
    return fig


# Marker per gruppo nello score plot (oltre al colore) — migliora la distinzione
_PCA_MARKERS = ["o", "s", "^", "D", "v", "P", "X", "<", ">", "*", "h", "d", "p"]

def make_multivariate_figure(data, n, cols=None, active=None, max_components=10,
                             labels=None, cmap=None):
    """PCA su colonne e campioni selezionati.

    cols           : lista di colonne chimiche da includere (default = tutte le
                     numeriche). Troncata a `max_components`.
    active         : maschera booleana dei campioni da considerare (default = tutti).
    max_components : numero massimo di componenti chimici ammessi in input.
    labels         : etichette di classificazione (len=n) per colorare lo score plot.
    cmap           : mappa {label: colore}. Default DETAIL_COLORS.

    I dati vengono standardizzati colonna per colonna (z-score:  x̃ = (x-μ)/σ),
    quindi la PCA è invariante rispetto all'unità della singola colonna
    (ossido wt% o elemento ppm). Output: score plot (PC1 vs PC2) + loading plot.
    """
    if active is None:
        active = np.ones(n, dtype=bool)
    if cmap is None:
        cmap = DETAIL_COLORS
    if cols is None:
        cols = [c for c in data if c != "Sample" and isinstance(data[c], np.ndarray)]
    # solo colonne realmente presenti, nell'ordine dato, troncate al cap
    cols = [c for c in cols if c in data and isinstance(data[c], np.ndarray)]
    if max_components and max_components > 0:
        cols = cols[:max_components]

    fig, axes = plt.subplots(1, 2, figsize=(14, 6), facecolor="#f8f8f8")
    n_samp = int(active.sum())
    fig.suptitle(f"Multivariate Statistics — PCA   "
                 f"({len(cols)} component{'s' if len(cols) != 1 else ''}, "
                 f"{n_samp} sample{'s' if n_samp != 1 else ''})",
                 fontsize=12, fontweight="bold")
    ax_sc, ax_ld = axes

    if len(cols) >= 2 and n_samp >= 3:
        X = np.column_stack([gcol(data, c, n) for c in cols])[active].copy()
        # NaN → media di colonna (sui campioni attivi)
        for j in range(X.shape[1]):
            m = np.nanmean(X[:, j])
            X[np.isnan(X[:, j]), j] = m if not np.isnan(m) else 0.0
        # standardizzazione (z-score)
        mu, sd = X.mean(0), X.std(0)
        sd[sd == 0] = 1.0
        Xs = (X - mu) / sd
        _, S, Vt = np.linalg.svd(Xs, full_matrices=False)
        var_exp = S**2 / (S**2).sum() * 100
        scores  = Xs @ Vt.T
        # ── score plot (PC1 vs PC2) ──────────────────────────────────────────
        lbl_a = labels[active] if labels is not None else None
        if lbl_a is not None:
            # un gruppo per colore+marker, nell'ordine della legenda (cmap)
            present = [g for g in cmap if g in set(lbl_a)]
            present += [g for g in np.unique(lbl_a) if g not in present]
            for k, g in enumerate(present):
                m = (lbl_a == g)
                ax_sc.scatter(scores[m, 0], scores[m, 1],
                              c=cmap.get(g, "#777"),
                              marker=_PCA_MARKERS[k % len(_PCA_MARKERS)],
                              edgecolors="k", linewidths=0.35, s=50,
                              alpha=0.88, zorder=3, label=g)
        else:
            ax_sc.scatter(scores[:, 0], scores[:, 1],
                          c="#7c6af7", edgecolors="k",
                          linewidths=0.35, s=50, alpha=0.88, zorder=3)
        ax_sc.set_xlabel(f"PC1 ({var_exp[0]:.1f}%)", fontsize=8)
        ax_sc.set_ylabel(f"PC2 ({var_exp[1]:.1f}%)", fontsize=8)
        ax_sc.set_title("PCA Score Plot", fontsize=9, fontweight="bold")
        ax_sc.grid(True, ls="--", alpha=0.35, lw=0.5)
        ax_sc.axhline(0, color="k", lw=0.4, alpha=0.3)
        ax_sc.axvline(0, color="k", lw=0.4, alpha=0.3)
        if lbl_a is not None and ax_sc.get_legend_handles_labels()[0]:
            ax_sc.legend(fontsize=7, framealpha=0.85, markerscale=0.9,
                         loc="best")
        # ── loading plot ─────────────────────────────────────────────────────
        loadings = Vt[:2].T
        for i, col in enumerate(cols):
            ax_ld.annotate("", xy=(loadings[i,0], loadings[i,1]), xytext=(0,0),
                           arrowprops=dict(arrowstyle="->", color="#7c6af7", lw=1.2))
            ax_ld.text(loadings[i,0]*1.18, loadings[i,1]*1.18, _prettify(col),
                       ha="center", va="center", fontsize=7)
        ax_ld.add_patch(plt.Circle((0,0), 1, fill=False, color="#ccc", lw=0.8))
        ax_ld.set_xlim(-1.3, 1.3); ax_ld.set_ylim(-1.3, 1.3)
        ax_ld.set_aspect("equal")
        ax_ld.set_xlabel(f"PC1 ({var_exp[0]:.1f}%)", fontsize=8)
        ax_ld.set_ylabel(f"PC2 ({var_exp[1]:.1f}%)", fontsize=8)
        ax_ld.set_title("PCA Loadings", fontsize=9, fontweight="bold")
        ax_ld.grid(True, ls="--", alpha=0.35, lw=0.5)
        ax_ld.axhline(0, color="k", lw=0.4, alpha=0.3)
        ax_ld.axvline(0, color="k", lw=0.4, alpha=0.3)
    else:
        msg = ("Select at least 2 components and 3 samples for PCA"
               if len(cols) < 2 or n_samp < 3 else "Not enough data for PCA")
        for ax in axes:
            ax.text(0.5, 0.5, msg, ha="center", va="center",
                    transform=ax.transAxes, fontsize=11, color="#888")
            ax.axis("off")
    fig.tight_layout(rect=[0, 0, 1, .96])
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

class _CurveNavigator:
    """Unity Animation-Curve-Editor style viewport navigation for a single
    matplotlib Axes hosted in a resizable floating pop-out window.

    • Wheel                  → zoom X and Y together, anchored on the cursor.
    • Ctrl + wheel            → zoom X only (Y interval untouched).
    • Shift + wheel           → zoom Y only (X interval untouched).
    • Middle-mouse drag       → pan (both axes; grab-and-move semantics).
    • Drag range-bar body     → pan that axis only.
    • Drag range-bar end-cap  → zoom that axis only (opposite end fixed).

    `ax.get_xlim()/get_ylim()` are the single source of truth for the
    viewport — the range bars just read/write the same values, so wheel
    zoom, middle-drag pan and the bars always stay in sync.
    """

    ZOOM_STEP      = 0.85   # per wheel-notch multiplicative zoom factor
    MIN_SPAN_FRAC  = 0.002  # smallest allowed interval, as a fraction of the full data range
    HANDLE_TOL_PX  = 14

    def __init__(self, canvas, ax, bar_x, bar_y, full_xlim, full_ylim):
        self.canvas = canvas
        self.tkw    = canvas.get_tk_widget()
        self.ax     = ax
        self.bar_x  = bar_x
        self.bar_y  = bar_y
        # Guard against a degenerate/flat data range (all points share one value).
        self.full_xlim = full_xlim if full_xlim[1] > full_xlim[0] else (full_xlim[0] - 1, full_xlim[0] + 1)
        self.full_ylim = full_ylim if full_ylim[1] > full_ylim[0] else (full_ylim[0] - 1, full_ylim[0] + 1)
        self._pan_start = None   # (px, py, x0, x1, y0, y1)
        self._bar_drag  = None   # (axis, mode, start_val, lo0, hi0)

        self.ax.set_aspect("auto")   # equal-aspect fights independent per-axis zoom

        self.tkw.bind("<MouseWheel>",         self._on_wheel_both)
        self.tkw.bind("<Control-MouseWheel>", self._on_wheel_x)
        self.tkw.bind("<Shift-MouseWheel>",   self._on_wheel_y)

        canvas.mpl_connect("button_press_event",   self._on_press)
        canvas.mpl_connect("motion_notify_event",  self._on_motion)
        canvas.mpl_connect("button_release_event", self._on_release)
        canvas.mpl_connect("resize_event", lambda e: self._redraw_bars())

        self._redraw_bars()

    # ── coordinate helpers ───────────────────────────────────────────────────

    def _pointer_in_main_axes(self, tk_event):
        try:
            renderer = self.canvas.get_renderer()
        except Exception:
            return False
        h = self.tkw.winfo_height()
        mpl_y = h - tk_event.y
        bb = self.ax.get_window_extent(renderer)
        return bb.x0 <= tk_event.x <= bb.x1 and bb.y0 <= mpl_y <= bb.y1

    def _pixel_to_data(self, tk_event):
        h = self.tkw.winfo_height()
        mpl_y = h - tk_event.y
        return self.ax.transData.inverted().transform((tk_event.x, mpl_y))

    def _min_width(self, full):
        return (full[1] - full[0]) * self.MIN_SPAN_FRAC

    def _clamp_span(self, lo, hi, full):
        """Clamp an interval so its width never exceeds the full data range
        (zooming out stops exactly where there is no more data to reveal)
        and the interval always stays fully inside `full` — a handle can
        never end up positioned or rendered outside the visible range bar,
        even mid-drag with the mouse far past the window's edge.
        """
        full_lo, full_hi = full
        full_w = full_hi - full_lo
        if full_w <= 0:
            full_w = 1.0
        min_w = full_w * self.MIN_SPAN_FRAC
        w = max(min_w, min(hi - lo, full_w))
        c = (lo + hi) / 2
        lo, hi = c - w / 2, c + w / 2
        if lo < full_lo:
            hi += full_lo - lo
            lo = full_lo
        if hi > full_hi:
            lo -= hi - full_hi
            hi = full_hi
        return lo, hi

    # ── wheel zoom (raw Tk bindings — modifier state is reliable without focus) ─

    def _on_wheel_both(self, event):
        if not self._pointer_in_main_axes(event):
            return "break"
        self._zoom(event, True, True, 1 if event.delta > 0 else -1)
        return "break"

    def _on_wheel_x(self, event):
        if not self._pointer_in_main_axes(event):
            return "break"
        self._zoom(event, True, False, 1 if event.delta > 0 else -1)
        return "break"

    def _on_wheel_y(self, event):
        if not self._pointer_in_main_axes(event):
            return "break"
        self._zoom(event, False, True, 1 if event.delta > 0 else -1)
        return "break"

    def _zoom(self, tk_event, do_x, do_y, direction):
        xa, ya = self._pixel_to_data(tk_event)
        factor = self.ZOOM_STEP if direction > 0 else 1.0 / self.ZOOM_STEP
        if do_x:
            x0, x1 = self.ax.get_xlim()
            nx0, nx1 = self._clamp_span(xa - (xa - x0) * factor,
                                         xa + (x1 - xa) * factor, self.full_xlim)
            self.ax.set_xlim(nx0, nx1)
        if do_y:
            y0, y1 = self.ax.get_ylim()
            ny0, ny1 = self._clamp_span(ya - (ya - y0) * factor,
                                         ya + (y1 - ya) * factor, self.full_ylim)
            self.ax.set_ylim(ny0, ny1)
        self._redraw_bars()
        self.canvas.draw_idle()

    # ── middle-mouse pan + range-bar drag (native mpl events: inaxes already resolved) ─

    def _on_press(self, event):
        if event.button == 2 and event.inaxes is self.ax:
            x0, x1 = self.ax.get_xlim(); y0, y1 = self.ax.get_ylim()
            self._pan_start = (event.x, event.y, x0, x1, y0, y1)
            try: self.tkw.config(cursor="fleur")
            except Exception: pass
        elif event.inaxes is self.bar_x:
            self._start_bar_drag("x", event)
        elif event.inaxes is self.bar_y:
            self._start_bar_drag("y", event)

    def _on_motion(self, event):
        if self._pan_start is not None:
            if event.x is None or event.y is None:
                return
            sx, sy, x0, x1, y0, y1 = self._pan_start
            bb = self.ax.get_window_extent()
            if bb.width <= 0 or bb.height <= 0:
                return
            dx_data = -(event.x - sx) * (x1 - x0) / bb.width
            dy_data = -(event.y - sy) * (y1 - y0) / bb.height
            nx0, nx1 = self._clamp_span(x0 + dx_data, x1 + dx_data, self.full_xlim)
            ny0, ny1 = self._clamp_span(y0 + dy_data, y1 + dy_data, self.full_ylim)
            self.ax.set_xlim(nx0, nx1)
            self.ax.set_ylim(ny0, ny1)
            self._redraw_bars()
            self.canvas.draw_idle()
        elif self._bar_drag is not None:
            self._update_bar_drag(event)

    def _on_release(self, event):
        if self._pan_start is not None:
            self._pan_start = None
            try: self.tkw.config(cursor="")
            except Exception: pass
        self._bar_drag = None

    # ── range bars (visible-interval controls) ───────────────────────────────

    def _bar_value_at(self, axis, event):
        """Convert a raw mouse-pixel position to a data value along one bar's
        own axis, using ONLY the along-axis pixel coordinate (event.x for the
        horizontal bar, event.y for the vertical one).

        Deliberately ignores the perpendicular pixel coordinate and
        event.inaxes/xdata/ydata: those depend on the pointer currently being
        inside the (thin) bar's bounding box, so a drag that drifts a few
        pixels off the strip would otherwise lose tracking or jump to a
        wrong value computed through a different axes' transform.
        """
        bar = self.bar_x if axis == "x" else self.bar_y
        inv = bar.transData.inverted()
        if axis == "x":
            return inv.transform((event.x, 0))[0]
        return inv.transform((0, event.y))[1]

    def _start_bar_drag(self, axis, event):
        bar  = self.bar_x if axis == "x" else self.bar_y
        full = self.full_xlim if axis == "x" else self.full_ylim
        lo, hi = self.ax.get_xlim() if axis == "x" else self.ax.get_ylim()
        if event.x is None or event.y is None:
            return
        val_e = self._bar_value_at(axis, event)
        if axis == "x":
            px_lo = bar.transData.transform((lo, 0))[0]
            px_hi = bar.transData.transform((hi, 0))[0]
            px_e  = event.x
        else:
            px_lo = bar.transData.transform((0, lo))[1]
            px_hi = bar.transData.transform((0, hi))[1]
            px_e  = event.y
        if abs(px_e - px_lo) <= self.HANDLE_TOL_PX:
            mode = "lo"
        elif abs(px_e - px_hi) <= self.HANDLE_TOL_PX:
            mode = "hi"
        elif lo <= val_e <= hi:
            mode = "body"
        else:
            # Click on the empty track outside the visible interval → jump there.
            w = hi - lo
            nlo, nhi = self._clamp_span(val_e - w / 2, val_e + w / 2, full)
            if axis == "x": self.ax.set_xlim(nlo, nhi)
            else:           self.ax.set_ylim(nlo, nhi)
            self._redraw_bars()
            self.canvas.draw_idle()
            return
        self._bar_drag = (axis, mode, val_e, lo, hi)
        try:
            self.tkw.config(cursor="sb_h_double_arrow" if axis == "x" else "sb_v_double_arrow")
        except Exception:
            pass

    def _update_bar_drag(self, event):
        axis, mode, start_val, lo0, hi0 = self._bar_drag
        if event.x is None or event.y is None:
            return
        full = self.full_xlim if axis == "x" else self.full_ylim
        cur = self._bar_value_at(axis, event)
        min_w = self._min_width(full)
        if mode == "body":
            delta = cur - start_val
            lo, hi = lo0 + delta, hi0 + delta
        elif mode == "lo":
            lo, hi = min(cur, hi0 - min_w), hi0
        else:  # "hi"
            lo, hi = lo0, max(cur, lo0 + min_w)
        lo, hi = self._clamp_span(lo, hi, full)
        if axis == "x": self.ax.set_xlim(lo, hi)
        else:           self.ax.set_ylim(lo, hi)
        self._redraw_bars()
        self.canvas.draw_idle()

    def _redraw_bars(self):
        x0, x1 = self.ax.get_xlim()
        y0, y1 = self.ax.get_ylim()
        fx0, fx1 = self.full_xlim
        fy0, fy1 = self.full_ylim

        bx = self.bar_x
        bx.clear()
        bx.set_xlim(fx0, fx1); bx.set_ylim(0, 1); bx.axis("off")
        bx.add_patch(mpatches.Rectangle((fx0, 0.20), fx1 - fx0, 0.6,
                     facecolor="#3a3a55", edgecolor="none", zorder=1))
        bx.add_patch(mpatches.Rectangle((x0, 0.20), x1 - x0, 0.6,
                     facecolor=ACCENT, edgecolor="white", linewidth=0.8, zorder=2))
        cap_w = (fx1 - fx0) * 0.024
        for xv in (x0, x1):
            bx.add_patch(mpatches.Rectangle((xv - cap_w / 2, 0.0), cap_w, 1.0,
                         facecolor="white", edgecolor="#222", linewidth=1.0, zorder=3))

        by = self.bar_y
        by.clear()
        by.set_ylim(fy0, fy1); by.set_xlim(0, 1); by.axis("off")
        by.add_patch(mpatches.Rectangle((0.20, fy0), 0.6, fy1 - fy0,
                     facecolor="#3a3a55", edgecolor="none", zorder=1))
        by.add_patch(mpatches.Rectangle((0.20, y0), 0.6, y1 - y0,
                     facecolor=ACCENT, edgecolor="white", linewidth=0.8, zorder=2))
        cap_h = (fy1 - fy0) * 0.024
        for yv in (y0, y1):
            by.add_patch(mpatches.Rectangle((0.0, yv - cap_h / 2), 1.0, cap_h,
                         facecolor="white", edgecolor="#222", linewidth=1.0, zorder=3))

        self.canvas.draw_idle()


class PlotTab(tk.Frame):
    """
    Hosts a matplotlib Figure with navigation toolbar.
    LEFT-click  → on_pick(sample_idx)
    RIGHT-click → on_exclude(sample_idx)
    highlight_samples / clear_highlight manage the yellow selection rings.
    replace_figure swaps in a freshly built figure (exclusion refresh).
    """

    def __init__(self, parent, figure, on_pick=None, on_exclude=None,
                 on_axis_click=None, **kw):
        super().__init__(parent, bg=APP_BG, **kw)
        self._on_pick       = on_pick
        self._on_exclude    = on_exclude
        self._on_axis_click = on_axis_click
        self._sel_artists   = []
        self._unit_buttons  = {}   # col_key -> Button
        self._float_windows = []   # open pop-out Toplevels (double-click)
        self._pending_yview = None # scroll fraction to restore after replace_figure
        self._setup_canvas(figure)

    # ── canvas setup / replacement ────────────────────────────────────────────

    def _setup_canvas(self, figure):
        """Build (or rebuild) canvas + toolbar + unit-bar for a given figure."""
        # ── vertically scrollable viewport hosting the figure ─────────────────
        holder = tk.Frame(self, bg=APP_BG)
        vsb = ttk.Scrollbar(holder, orient="vertical")
        scroll = tk.Canvas(holder, bg=APP_BG, highlightthickness=0,
                           yscrollcommand=vsb.set, yscrollincrement=40)
        vsb.config(command=scroll.yview)
        vsb.pack(side=tk.RIGHT, fill=tk.Y)
        scroll.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        canvas = FigureCanvasTkAgg(figure, master=scroll)
        canvas.draw()
        self.canvas  = canvas
        self._scroll = scroll
        self._win_id = scroll.create_window(0, 0, anchor="nw",
                                            window=canvas.get_tk_widget())
        self._init_grid_layout(figure)
        scroll.bind("<Configure>", lambda e: self._relayout(e.width))

        # Mouse wheel scrolls the grid while the pointer is over the plots
        def _wheel(e):
            scroll.yview_scroll(-1 if e.delta > 0 else 1, "units")
        tkw = canvas.get_tk_widget()
        tkw.bind("<Enter>", lambda e: scroll.bind_all("<MouseWheel>", _wheel), add="+")
        tkw.bind("<Leave>", lambda e: scroll.unbind_all("<MouseWheel>"), add="+")

        # ── toolbar (bottom) ──────────────────────────────────────────────────
        tb_frame = tk.Frame(self, bg=PANEL_BG)
        tb_frame.pack(side=tk.BOTTOM, fill=tk.X)
        tb = NavigationToolbar2Tk(canvas, tb_frame)
        tb.config(background=PANEL_BG)
        for w in tb.winfo_children():
            try: w.config(bg=PANEL_BG, fg=TEXT)
            except: pass
        tb.update()

        # ── unit-conversion button bar (top, packed before canvas) ────────────
        self._build_unit_bar(figure)

        # ── scrollable grid (fills remaining space) ───────────────────────────
        holder.pack(side=tk.TOP, fill=tk.BOTH, expand=True)
        canvas.mpl_connect("pick_event",         self._on_pick_event)
        canvas.mpl_connect("button_press_event", self._on_button_press)

    # ── 3-column scrollable grid of square cells ──────────────────────────────

    _GRID_COLS = 3

    def _init_grid_layout(self, figure):
        """Collect the subplots to show as grid cells and detach the
        figure-level legend so it can be re-flowed under the title."""
        self._cells = []
        for ax in figure.axes:
            # Empty filler axes (axis off, nothing drawn) are dropped so the
            # grid is compacted; ternary / message axes have artists and stay.
            if (ax.axison or ax.collections or ax.lines or ax.patches
                    or ax.texts or ax.images):
                self._cells.append(ax)
            else:
                ax.set_visible(False)
        self._leg_entries = None
        self._legend      = None
        self._leg_ncol    = None
        self._leg_h       = 0
        self._leg_unit_w  = None
        self._last_size   = None
        if figure.legends:
            old = figure.legends[0]
            handles = getattr(old, "legend_handles", None)
            if handles is None:                 # matplotlib < 3.7
                handles = old.legendHandles
            labels  = [t.get_text() for t in old.get_texts()]
            self._leg_entries = (list(handles), labels)
            old.remove()

    def _place_legend(self, width, s):
        """(Re)create the figure legend centred under the title with as many
        columns as fit in `width`; return its height in pixels."""
        if not self._leg_entries:
            return 0
        fig = self.canvas.figure
        handles, labels = self._leg_entries
        renderer = self.canvas.get_renderer()
        if self._leg_unit_w is None:
            probe = fig.legend(handles, labels, ncol=1, fontsize=8)
            self._leg_unit_w = probe.get_window_extent(renderer).width
            probe.remove()
        ncol = max(1, min(len(labels),
                          int((width - 20 * s) // (self._leg_unit_w * 1.05))))
        if self._legend is None or ncol != self._leg_ncol:
            if self._legend is not None:
                self._legend.remove()
            self._legend = fig.legend(handles, labels, loc="upper center",
                                      ncol=ncol, fontsize=8, framealpha=0.85)
            self._leg_ncol = ncol
            self._leg_h = self._legend.get_window_extent(renderer).height + 6 * s
        return self._leg_h

    def _relayout(self, width):
        """Place every cell in a 3-column grid of square cells as wide as the
        viewport; the figure grows in height and scrolls vertically."""
        if width < 60 or not self._cells:
            return
        fig = self.canvas.figure
        s = fig.dpi / 72.0                      # points → pixels
        ncols = self._GRID_COLS
        nrows = -(-len(self._cells) // ncols)
        cell  = width / ncols
        head  = (30 if fig._suptitle is not None else 8) * s
        leg_h = self._place_legend(width, s)
        top   = head + leg_h
        height = int(round(top + nrows * cell + 16 * s))
        if self._last_size == (width, height):
            return
        self._last_size = (width, height)

        ml, mr, mt, mb = 58 * s, 14 * s, 24 * s, 42 * s   # label/title margins
        w = max(cell - ml - mr, 10)
        h = max(cell - mt - mb, 10)
        for k, ax in enumerate(self._cells):
            r, c = divmod(k, ncols)
            x0 = c * cell + ml
            y1 = top + r * cell + mt + h        # bottom edge, from the top
            ax.set_position([x0 / width, 1 - y1 / height, w / width, h / height])
        if fig._suptitle is not None:
            fig._suptitle.set_y(1 - 8 * s / height)
        if self._legend is not None:
            self._legend.set_bbox_to_anchor((0.5, 1 - head / height),
                                            transform=fig.transFigure)
        # Resizing the hosted widget triggers matplotlib's own resize + redraw
        self._scroll.itemconfigure(self._win_id, width=width, height=height)
        self._scroll.configure(scrollregion=(0, 0, width, height))
        if self._pending_yview is not None:
            self._scroll.yview_moveto(self._pending_yview)
            self._pending_yview = None

    def _build_unit_bar(self, figure):
        """Scan figure axes for controllable columns and build a button bar."""
        # Collect unique col_key → current axis label
        cols = {}   # col_key -> current label text (already reflects col_units)
        for ax in figure.axes:
            for col, get_lbl in [(getattr(ax, '_x_col', None), ax.get_xlabel),
                                  (getattr(ax, '_y_col', None), ax.get_ylabel)]:
                if col and col not in cols:
                    cols[col] = get_lbl() or _prettify(col)
        self._unit_buttons = {}
        if not cols or not self._on_axis_click:
            return
        bar = tk.Frame(self, bg=PANEL_BG, pady=2)
        bar.pack(side=tk.TOP, fill=tk.X)
        tk.Label(bar, text="⟳", bg=PANEL_BG, fg=TEXT_DIM,
                 font=("Segoe UI", 9)).pack(side=tk.LEFT, padx=(8, 2))
        for col, lbl_text in cols.items():
            btn = tk.Button(
                bar, text=lbl_text,
                bg="#35355a", fg=TEXT, activebackground=ACCENT,
                activeforeground="white", relief="raised", bd=1,
                font=("Segoe UI", 8, "bold"), cursor="hand2",
                padx=8, pady=1,
                command=lambda c=col: self._on_axis_click(c)
            )
            btn.pack(side=tk.LEFT, padx=3, pady=2)
            self._unit_buttons[col] = btn

    def replace_figure(self, new_fig):
        """Swap in a new figure (called after exclusion set or unit changes)."""
        self._sel_artists.clear()
        # Keep the scroll position across the swap (applied on next relayout)
        self._pending_yview = self._scroll.yview()[0]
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

    def _on_button_press(self, event):
        """Right-click near an x/y axis label → cycle unit (per-plot cache).
        Clicks INSIDE the axes area are ignored (those belong to pick/exclude logic).
        Double left-click anywhere inside a subplot → pop it out into its own
        resizable, independent floating window.
        """
        if event.dblclick and event.button == 1 and event.inaxes is not None:
            self._popout_axes(event.inaxes)
            return
        if event.button != 3 or not self._on_axis_click:
            return
        try:
            renderer = self.canvas.get_renderer()
        except Exception:
            try:
                self.canvas.draw()
                renderer = self.canvas.get_renderer()
            except Exception:
                return
        ex, ey = event.x, event.y
        for ax in self.canvas.figure.axes:
            x_col = getattr(ax, '_x_col', None)
            y_col = getattr(ax, '_y_col', None)
            if x_col is None and y_col is None:
                continue
            try:
                bb = ax.get_window_extent(renderer)
            except Exception:
                continue
            # Skip clicks that are inside the axes bounding box (data area)
            if bb.x0 <= ex <= bb.x1 and bb.y0 <= ey <= bb.y1:
                continue
            for label, col in [(ax.yaxis.label, y_col), (ax.xaxis.label, x_col)]:
                if not col:
                    continue
                hit = False
                # Primary: use label's own bounding box
                try:
                    lb = label.get_window_extent(renderer)
                    if lb.width > 1 and lb.height > 1:
                        pad = 6
                        hit = (lb.x0 - pad <= ex <= lb.x1 + pad and
                               lb.y0 - pad <= ey <= lb.y1 + pad)
                except Exception:
                    pass
                # Fallback: generous zone adjacent to axes bbox
                if not hit:
                    if col is y_col:
                        hit = ((bb.x0 - 80) <= ex < bb.x0 and bb.y0 <= ey <= bb.y1)
                    else:
                        hit = (bb.x0 <= ex <= bb.x1 and (bb.y0 - 60) <= ey < bb.y0)
                if hit:
                    self._on_axis_click(col)
                    return

    # ── double-click pop-out: independent floating window per graph ─────────

    def _popout_axes(self, src_ax):
        """Clone a single subplot into a brand-new Figure hosted in its own
        resizable Toplevel window, fully independent from the main tab
        (later exclusions / unit changes on the main tab do not affect it).
        """
        fig2 = plt.Figure(figsize=(9.4, 7.4), facecolor="#f8f8f8")
        gs = fig2.add_gridspec(2, 2, width_ratios=[38, 1], height_ratios=[38, 1],
                                wspace=0.015, hspace=0.03,
                                left=0.09, right=0.97, top=0.93, bottom=0.07)
        dst_ax = fig2.add_subplot(gs[0, 0])
        bar_y  = fig2.add_subplot(gs[0, 1])
        bar_x  = fig2.add_subplot(gs[1, 0])
        _clone_axes_content(src_ax, dst_ax)

        root = self.winfo_toplevel()
        win = tk.Toplevel(root)
        win.title(src_ax.get_title() or "Graph")
        win.geometry("950x760")
        win.minsize(480, 380)
        win.configure(bg=APP_BG)

        canvas2 = FigureCanvasTkAgg(fig2, master=win)
        canvas2.draw()

        tb_frame = tk.Frame(win, bg=PANEL_BG)
        tb_frame.pack(side=tk.BOTTOM, fill=tk.X)
        tb2 = NavigationToolbar2Tk(canvas2, tb_frame)
        tb2.config(background=PANEL_BG)
        for w in tb2.winfo_children():
            try: w.config(bg=PANEL_BG, fg=TEXT)
            except Exception: pass
        tb2.update()

        tk.Label(win, bg=PANEL_BG, fg=TEXT_DIM, font=("Segoe UI", 8),
                 text="Wheel = zoom X+Y  ·  Ctrl+Wheel = zoom X  ·  Shift+Wheel = zoom Y  ·  "
                      "Middle-drag = pan  ·  drag range-bar body = pan  ·  drag its ends = zoom"
                 ).pack(side=tk.BOTTOM, fill=tk.X, pady=(0, 2))

        canvas2.get_tk_widget().pack(side=tk.TOP, fill=tk.BOTH, expand=True)

        def _pick2(event):
            artist = event.artist
            if not hasattr(artist, "_sample_indices") or len(event.ind) == 0:
                return
            sample_idx = int(artist._sample_indices[event.ind[0]])
            btn = event.mouseevent.button
            if btn == 1 and self._on_pick:
                self._on_pick(sample_idx)
            elif btn == 3 and self._on_exclude:
                self._on_exclude(sample_idx)

        canvas2.mpl_connect("pick_event", _pick2)

        full_xlim = dst_ax.get_xlim()
        full_ylim = dst_ax.get_ylim()
        navigator = _CurveNavigator(canvas2, dst_ax, bar_x, bar_y, full_xlim, full_ylim)
        win._navigator = navigator   # keep a strong reference alive for the window's lifetime

        self._float_windows.append(win)
        def _on_close2():
            try: self._float_windows.remove(win)
            except ValueError: pass
            win.destroy()
        win.protocol("WM_DELETE_WINDOW", _on_close2)
        win.lift()
        win.focus_force()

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
            if not col:
                return 1.0
            # Mirror _make_unit_helpers._f (two regimes: oxide wt% vs element ppm)
            state = col_units.get(col)
            if state is None:
                state = _col_default_state(col, conv_factors)
            if not state:
                return 1.0
            if col in conv_factors:
                # oxide column: raw = wt%
                if state is True:
                    return 10000.0 / conv_factors[col][1]
                f0 = conv_factors[col][1]
                f1 = conv_factors.get(state, (None, f0))[1]
                return f1 / f0
            else:
                # element column: raw = ppm
                if state is True:
                    return 1.0
                if isinstance(state, str):
                    _, f_elem = _elem_oxide_factor(col, conv_factors)
                    f_dst = conv_factors.get(state, (None, f_elem or 1.0))[1]
                    return f_dst / 10000.0
                return 1.0
        def _lbl(col, base):
            if not col:
                return base
            state = col_units.get(col)
            if state is None:
                state = _col_default_state(col, conv_factors)
            if not state:
                return base
            if state is True:
                if col in conv_factors:
                    return conv_factors[col][0]
                return base   # element symbol, same as base
            return _prettify(state)
        for ax in self.canvas.figure.axes:
            x_col = getattr(ax, '_x_col', None)
            y_col = getattr(ax, '_y_col', None)
            if x_col is None and y_col is None:
                continue
            fx, fy = _factor(x_col), _factor(y_col)
            for child in ax.get_children():
                if not hasattr(child, '_x_orig'):
                    continue
                new_x = convert_values(
                    child._x_orig,
                    x_col,
                    col_units.get(x_col, False),
                    conv_factors
                )

                new_y = convert_values(
                    child._y_orig,
                    y_col,
                    col_units.get(y_col, False),
                    conv_factors
                )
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

        cols = ("Sample","Recycling","Sand Provenance")
        self.tree = ttk.Treeview(self, columns=cols, show="headings",
                                 style="Cls.Treeview", selectmode="extended")
        self.tree.column("Sample",           width=140, anchor="w", minwidth=80)
        self.tree.column("Recycling",        width=200, anchor="w", minwidth=120)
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


# ── Results table ─────────────────────────────────────────────────────────────

class _SimpleEvent:
    """Minimal stand-in for a Tk event, carrying only the (x, y) coordinates
    (tree-relative) that _on_doubleclick needs from tree.identify_row/column."""
    def __init__(self, x, y):
        self.x = x
        self.y = y


class ResultsTab(tk.Frame):
    """Riepilogo di tutte le classificazioni per campione."""

    def __init__(self, parent, samples, glass_detail, flux_lbl, sand_lbl, recycling_lbl,
                 colourants_lbl=None, decolourants_lbl=None,
                 on_reactivate=None, on_toggle_multi=None,
                 on_select=None, on_select_multi=None,
                 data=None, conv_factors=None,
                 on_open_rules_view=None, **kw):
        super().__init__(parent, bg=APP_BG, **kw)
        self._idx_to_item   = {}
        self._item_to_idx   = {}
        self._original_tags = {}
        self._on_reactivate      = on_reactivate
        self._on_toggle_multi    = on_toggle_multi
        self._on_select          = on_select
        self._on_select_multi    = on_select_multi
        self._data               = data
        self._conv_factors       = conv_factors or {}
        self._on_open_rules_view = on_open_rules_view
        self._pending_select     = None
        self._suppress_next_click = False
        self._sort_state          = {}   # col -> ascending? (toggles per click)

        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure("Res.Treeview",
                        background="#2a2a3e", foreground=TEXT,
                        fieldbackground="#2a2a3e", rowheight=26,
                        font=("Segoe UI",9))
        style.configure("Res.Treeview.Heading",
                        background=ACCENT, foreground="white",
                        font=("Segoe UI",9,"bold"), relief="flat")
        style.map("Res.Treeview",
                  background=[("selected","#4a4a8a")],
                  foreground=[("selected","white")])

        _col_lbl  = colourants_lbl   if colourants_lbl   is not None else ["Unknown"] * len(samples)
        _dcol_lbl = decolourants_lbl if decolourants_lbl is not None else ["Unknown"] * len(samples)

        # Column spec: (display label, rules group, value source, width, minwidth,
        #               csv header). Tab columns appear only if their rules group
        # defines at least one constraint. "Sample" (group None) is always shown.
        col_specs = [
            ("Sample",          None,                          samples,        120,  80, "Sample"),
            ("Classification",  "Classification",              glass_detail,   160, 120, "Classification"),
            ("Flux",            "Flux",                        flux_lbl,       130,  90, "Flux"),
            ("Sand Provenance", "Sand Provenance",             sand_lbl,       190, 130, "Sand_Provenance"),
            ("Recycling",       "Recycling",                   recycling_lbl,  130, 100, "Recycling"),
            ("Colourants",      "Colourants",                  _col_lbl,       120,  90, "Colourants"),
            ("Decolourants",    "Decolourants and Opacifiers", _dcol_lbl,      130,  90, "Decolourants"),
        ]
        active_specs = [sp for sp in col_specs
                        if sp[1] is None or group_has_constraints(sp[1])]
        # Raw label per column/sample — the single source of truth used for
        # sorting, CSV export and the double-click rules lookup.
        self._value_sources = [sp[2] for sp in active_specs]
        self._csv_headers   = [sp[5] for sp in active_specs]
        self._col_groups    = [sp[1] for sp in active_specs]   # rules group per column (None for Sample)

        n = len(samples)
        # Per-cell status (green/yellow/gray) + which category earned it, one
        # pair of arrays per classification column — each cell of a group is
        # colored on its own merits, not the whole row. ttk.Treeview has no
        # per-cell background/foreground, so a same-colored real tk.Label is
        # overlaid on top of each green/yellow cell via .place(), sized and
        # positioned from tree.bbox() and kept in sync on scroll/resize/sort/tab
        # switch (see _redraw_status_dots) — this fully covers the cell, giving
        # the same look (colored bg + colored text) as the Rules window.
        status_by_col   = []
        best_cls_by_col = []
        for group in self._col_groups:
            if group is None or self._data is None:
                status_by_col.append(None)
                best_cls_by_col.append(None)
            else:
                st, bc = compute_cell_status(self._data, n, group, _TOLERANCE_PCT)
                status_by_col.append(st)
                best_cls_by_col.append(bc)
        self._status_by_col      = status_by_col
        self._best_cls_by_col    = best_cls_by_col
        self._status_widgets     = []
        self._dot_redraw_pending = False
        self._last_overlay_click = None   # (iid, col_name, monotonic_time) for manual double-click detection

        cols = tuple(sp[0] for sp in active_specs)
        self.tree = ttk.Treeview(self, columns=cols, show="headings",
                                 style="Res.Treeview", selectmode="extended")
        for label, _group, _src, width, minwidth, _csv in active_specs:
            self.tree.column(label, width=width, anchor="w", minwidth=minwidth)
            self.tree.heading(label, text=label,
                              command=lambda c=label: self._sort_by(c))

        self.tree.tag_configure("excluded", foreground=EXCL_FG, background=EXCL_BG)

        for i, s in enumerate(samples):
            iid = self.tree.insert("", tk.END,
                                   values=tuple(src[i] for src in self._value_sources),
                                   tags=("normal",))
            self._idx_to_item[i]   = iid
            self._item_to_idx[iid] = i
            self._original_tags[i] = "normal"

        vsb = ttk.Scrollbar(self, orient="vertical",   command=self.tree.yview)
        hsb = ttk.Scrollbar(self, orient="horizontal", command=self.tree.xview)

        def _yset(*args):
            vsb.set(*args)
            self._schedule_dot_redraw()

        def _xset(*args):
            hsb.set(*args)
            self._schedule_dot_redraw()

        self.tree.configure(yscrollcommand=_yset, xscrollcommand=_xset)
        vsb.pack(side=tk.RIGHT,  fill=tk.Y)
        hsb.pack(side=tk.BOTTOM, fill=tk.X)
        self.tree.pack(fill=tk.BOTH, expand=True)

        bar = tk.Frame(self, bg=PANEL_BG, pady=5)
        bar.pack(fill=tk.X)
        tk.Label(bar, text="Right-click to exclude/reactivate  •  Ctrl/Shift+click for multi-select  •"
                            "  green = matched  •  yellow = near miss (double-click for details)",
                 bg=PANEL_BG, fg=TEXT_DIM, font=("Segoe UI",8,"italic")
                 ).pack(side=tk.RIGHT, padx=12)
        self.tree.bind("<Button-3>",        self._on_rightclick)
        self.tree.bind("<ButtonRelease-1>", self._on_leftclick)
        self.tree.bind("<Double-Button-1>", self._on_doubleclick)
        self.tree.bind("<Configure>", self._schedule_dot_redraw)
        self.tree.bind("<Map>",       self._schedule_dot_redraw)
        self._schedule_dot_redraw()

    # ── per-cell status overlay (real colored Labels, matching the Rules window) ─

    # Same palette as the Rules window's "actual value" column (constraint_status).
    _STATUS_COLORS = {
        "green":  ("#163b2a", "#7fcea0"),
        "yellow": ("#3b3416", "#d9c168"),
    }   # 'gray' intentionally has no entry: falls through to the plain row look

    def _schedule_dot_redraw(self, *_):
        """Debounced redraw — coalesces bursts of scroll/resize/configure events."""
        if self._dot_redraw_pending:
            return
        self._dot_redraw_pending = True
        self.after(1, self._redraw_status_dots)

    def _redraw_status_dots(self):
        """Overlay a same-colored tk.Label (bg+fg, like the Rules window) on
        top of every green/yellow classification cell — ttk.Treeview can't
        color individual cells itself, so this covers the cell exactly,
        showing the same text the Treeview already has underneath."""
        self._dot_redraw_pending = False
        for w in self._status_widgets:
            try: w.destroy()
            except tk.TclError: pass
        self._status_widgets = []
        columns = self.tree["columns"]
        for iid in self.tree.get_children(""):
            idx = self._item_to_idx.get(iid)
            if idx is None:
                continue
            if "excluded" in self.tree.item(iid, "tags"):
                continue   # keep the excluded row's own dimmed look
            for col_i, col_name in enumerate(columns):
                status_arr = self._status_by_col[col_i] if col_i < len(self._status_by_col) else None
                if status_arr is None:
                    continue
                colors = self._STATUS_COLORS.get(status_arr[idx])
                if colors is None:
                    continue   # gray/no-match — leave the default row background showing
                bbox = self.tree.bbox(iid, col_name)
                if not bbox:
                    continue   # row/column not currently visible (scrolled out, tab not selected, ...)
                x, y, w, h = bbox
                if w <= 0 or h <= 0:
                    continue
                bg, fg = colors
                if status_arr[idx] == "yellow":
                    # The assigned label is literally "Unknown" for a yellow
                    # near miss — show the near-miss category instead, with a
                    # "?" marking it as not a full (green) match.
                    best_cls_arr = self._best_cls_by_col[col_i] if col_i < len(self._best_cls_by_col) else None
                    near_miss = best_cls_arr[idx] if best_cls_arr is not None else ""
                    cell_text = f"{near_miss}?" if near_miss else self.tree.set(iid, col_name)
                else:
                    cell_text = self.tree.set(iid, col_name)
                lbl = tk.Label(self.tree, text=cell_text,
                               bg=bg, fg=fg, font=("Segoe UI", 9),
                               anchor="w", padx=4, bd=0, highlightthickness=0)
                lbl.place(x=x, y=y, width=w, height=h)
                # The label physically covers the cell, so forward its clicks
                # to the tree as synthetic events at the equivalent tree-relative
                # coordinates — this keeps native row selection AND our own
                # <ButtonRelease-1>/<Button-3> handlers (which rely on
                # tree.identify_row/column) working exactly as before.
                # Tk's event_generate refuses to synthesize <Double-Button-1>
                # (it must arise from real click timing), so double-clicks on
                # the overlay are detected manually in _on_overlay_click.
                lbl.bind("<ButtonPress-1>", lambda e, w=lbl, iid=iid, c=col_name:
                         self._on_overlay_click(w, e, iid, c))
                lbl.bind("<ButtonRelease-1>", lambda e, w=lbl:
                         self._forward_to_tree(w, e, "<ButtonRelease-1>"))
                lbl.bind("<Button-3>", lambda e, w=lbl:
                         self._forward_to_tree(w, e, "<Button-3>"))
                self._status_widgets.append(lbl)

    _DOUBLE_CLICK_SEC = 0.5

    def _on_overlay_click(self, label, tk_event, iid, col_name):
        """A left-click landed on a colored overlay label: forward it to the
        tree (native row selection + our own <ButtonRelease-1> handler both
        rely on receiving it there), and separately track click timing on
        this exact (row, column) to detect a double-click ourselves."""
        self._forward_to_tree(label, tk_event, "<ButtonPress-1>")
        now  = time.monotonic()
        last = self._last_overlay_click
        self._last_overlay_click = (iid, col_name, now)
        if last is not None and last[0] == iid and last[1] == col_name \
                and (now - last[2]) < self._DOUBLE_CLICK_SEC:
            self._last_overlay_click = None
            x = label.winfo_x() + tk_event.x
            y = label.winfo_y() + tk_event.y
            ev = _SimpleEvent(x, y)
            self._on_doubleclick(ev)

    def _forward_to_tree(self, label, tk_event, seq):
        x = label.winfo_x() + tk_event.x
        y = label.winfo_y() + tk_event.y
        self.tree.event_generate(seq, x=x, y=y, state=tk_event.state)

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
                self.tree.item(iid, tags=(self._original_tags[idx],))
        self.tree.selection_set([])
        self._schedule_dot_redraw()

    def _sort_by(self, col):
        """Reorder rows alphabetically by the clicked column. Each click on the
        same header toggles ascending/descending. Row identities (iids) are kept,
        so index mappings and exclusion tags stay valid."""
        ascending = not self._sort_state.get(col, False)
        self._sort_state[col] = ascending
        items = list(self.tree.get_children(""))
        items.sort(key=lambda iid: str(self.tree.set(iid, col)).lower(),
                   reverse=not ascending)
        for pos, iid in enumerate(items):
            self.tree.move(iid, "", pos)
        # Show sort direction on the active header, clear the others.
        for c in self.tree["columns"]:
            self.tree.heading(c, text=f"{c}  {'▲' if ascending else '▼'}"
                                       if c == col else c)
        self._schedule_dot_redraw()

    def export_csv(self, path):
        """Export raw labels (self._value_sources), never the status-emoji
        decorated display text, in the table's current (possibly sorted) row order."""
        import csv as _csv
        with open(path, "w", newline="") as f:
            w = _csv.writer(f)
            w.writerow(self._csv_headers)
            for iid in self.tree.get_children():
                idx = self._item_to_idx[iid]
                w.writerow([src[idx] for src in self._value_sources])

    def _on_leftclick(self, event):
        if self._suppress_next_click:
            self._suppress_next_click = False
            return
        if event.state & (0x0004 | 0x0001):
            self.after(0, self._fire_multi)
            return
        iid = self.tree.identify_row(event.y)
        if not iid:
            return
        idx = self._item_to_idx.get(iid)
        if idx is not None and self._on_select:
            if self._pending_select is not None:
                self.after_cancel(self._pending_select)
            self._pending_select = self.after(250, lambda i=idx: self._fire_select(i))

    def _fire_select(self, idx):
        self._pending_select = None
        if self._on_select:
            self._on_select(idx)

    def _fire_multi(self):
        indices = [self._item_to_idx[iid] for iid in self.tree.selection()
                   if iid in self._item_to_idx]
        if indices and self._on_select_multi:
            self._on_select_multi(indices)

    def _on_doubleclick(self, event):
        if self._pending_select is not None:
            self.after_cancel(self._pending_select)
            self._pending_select = None
        self._suppress_next_click = True
        col_id = self.tree.identify_column(event.x)
        iid    = self.tree.identify_row(event.y)
        if not iid or not col_id:
            return
        cols = list(self.tree["columns"])
        try:
            col_idx = int(col_id[1:]) - 1
        except (ValueError, IndexError):
            return
        if not (0 <= col_idx < len(cols)):
            return
        col_name = cols[col_idx]
        group_map = {
            "Classification":  "Classification",
            "Flux":            "Flux",
            "Sand Provenance": "Sand Provenance",
            "Recycling":       "Recycling",
            "Colourants":      "Colourants",
            "Decolourants":    "Decolourants and Opacifiers",
        }
        group = group_map.get(col_name)
        if not group or not self._on_open_rules_view:
            return
        idx = self._item_to_idx.get(iid)
        if idx is None:
            return
        sample_name = self._value_sources[0][idx] if self._value_sources else f"S{idx+1}"
        # Prefer the category that actually earned this cell's status: for a
        # 'yellow' near-miss the assigned label is 'Unknown' (no classification
        # named "Unknown" exists), which would otherwise open an empty rules
        # view — best_cls names the near-miss category so its actual green/
        # yellow/red constraints are shown instead.
        best_cls_arr = self._best_cls_by_col[col_idx] if col_idx < len(self._best_cls_by_col) else None
        best_cls     = best_cls_arr[idx] if best_cls_arr is not None else ""
        cls_label    = best_cls or (self._value_sources[col_idx][idx]
                                     if col_idx < len(self._value_sources) else "Unknown")
        self.after(1, lambda g=group, c=cls_label, i=idx, s=sample_name:
                   self._on_open_rules_view(g, c, i, s))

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


# ── Raw data table ─────────────────────────────────────────────────────────────

class RawDataTab(tk.Frame):
    """Full data grid. Right-click any row to exclude/reactivate."""

    def __init__(self, parent, data, n, samples,
                 on_reactivate=None, on_toggle_multi=None,
                 on_select=None, on_select_multi=None,
                 on_unit_toggle=None, conv_factors=None,
                 pca_cols=None, on_pca_col_toggle=None, **kw):
        super().__init__(parent, bg=APP_BG, **kw)
        self._idx_to_item     = {}
        self._item_to_idx     = {}
        self._on_reactivate   = on_reactivate
        self._on_toggle_multi = on_toggle_multi
        self._on_select       = on_select
        self._on_select_multi = on_select_multi
        self._on_unit_toggle  = on_unit_toggle
        self._on_pca_col_toggle = on_pca_col_toggle
        self._data            = data
        self._conv_factors    = conv_factors or {}   # oxide -> (element, factor)
        self._col_ppm         = {}                   # col_name -> bool
        self._col_unit_text   = {}                   # col_name -> current unit display label
        # Insieme delle colonne incluse nella PCA (default: tutte). Condiviso con l'app.
        self._pca_cols        = pca_cols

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
        if self._pca_cols is None:
            self._pca_cols = set()   # default: nessuna colonna selezionata per la PCA

        self.tree = ttk.Treeview(self, columns=all_cols, show="headings",
                                 style="Raw.Treeview", selectmode="extended")
        self.tree.column("Sample", width=110, minwidth=70, anchor="w")
        self.tree.heading("Sample", text="Sample")
        for c in elem_cols:
            self.tree.column(c, width=78, minwidth=50, anchor="e", stretch=False)
            self._col_unit_text[c] = _prettify(c)
            # left-click sull'header → include/escludi dalla PCA
            self.tree.heading(c, text=self._heading_text(c),
                              command=lambda c=c: self._fire_pca_toggle(c))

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
        tk.Label(bar, text="Right-click row: exclude  •  Ctrl/Shift+click: multi-select (= PCA rows)  •  "
                           "Click header ☑/☐: PCA column  •  Right-click header: change unit",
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

    def _heading_text(self, col):
        """Header label = PCA marker (☑ included / ☐ excluded) + current unit name."""
        base = self._col_unit_text.get(col, _prettify(col))
        mark = "☑ " if col in (self._pca_cols or set()) else "☐ "
        return mark + base

    def refresh_pca_heading(self, col=None):
        """Redraw header marker(s) after a PCA-column change."""
        cols = [col] if col else list(self._elem_cols)
        for c in cols:
            self.tree.heading(c, text=self._heading_text(c))

    def _fire_pca_toggle(self, col):
        if self._on_pca_col_toggle:
            self._on_pca_col_toggle(col)

    def get_selected_indices(self):
        """Sample indices currently highlighted in the grid (for PCA row selection)."""
        return [self._item_to_idx[iid] for iid in self.tree.selection()
                if iid in self._item_to_idx]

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
        """Cycle display form — local to Raw Data, NOT propagated to plots."""
        ctype, related = _col_type(col_name, self._conv_factors)
        if ctype == "oxide":
            states = _OXIDE_CYCLES.get(col_name, _DEFAULT_CYCLE)
        elif ctype == "element":
            # Exception elements (Mn, Fe, Pb) have two oxide forms → 3-state cycle
            states = _ELEM_CYCLES.get(col_name, (False, related))
        else:
            states = _DEFAULT_CYCLE

        current = self._col_ppm.get(col_name, False)
        try:
            idx = list(states).index(current)
        except ValueError:
            idx = -1
        self._apply_col_state(col_name, states[(idx + 1) % len(states)], ctype)

    def show_as(self, target):
        """Display every column of target's element in the form `target`
        (oxide name → wt%, element symbol → ppm). Used by RulesWindow so a
        unit switch there is mirrored here."""
        if target in self._conv_factors:
            elem = self._conv_factors[target][0]
        else:
            elem = target
        for col in self._elem_cols:
            ctype, related = _col_type(col, self._conv_factors)
            if ctype == "oxide":
                if self._conv_factors[col][0] != elem:
                    continue
                state = False if target == col else (True if target == elem else target)
            elif ctype == "element":
                if col != elem:
                    continue
                state = False if target == col else target
            else:
                continue
            self._apply_col_state(col, state, ctype)

    def _apply_col_state(self, col_name, state, ctype):
        self._col_ppm[col_name] = state

        heading, f = self._state_display(col_name, state, ctype)
        self._col_unit_text[col_name] = heading
        self.tree.heading(col_name, text=self._heading_text(col_name))

        arr = self._data.get(col_name)
        if arr is None:
            return
        col_idx = list(self.tree["columns"]).index(col_name)
        for i, iid in self._idx_to_item.items():
            v = arr[i] if i < len(arr) else np.nan
            vals = list(self.tree.item(iid, "values"))
            vals[col_idx] = _fmt(v * f)
            self.tree.item(iid, values=tuple(vals))
        # No propagation to plots — Raw Data conversions are purely local

    def _state_display(self, col_name, state, ctype="oxide"):
        """Return (heading_text, scale_factor_from_raw) for a given display state.

        Data conventions assumed:
          - element-symbol columns (B, Sr, Zr …) : raw values are element in ppm
          - oxide-named columns (SiO2, MnO …)    : raw values are oxide in wt%
        """
        if state is False:
            return _prettify(col_name), 1.0

        if isinstance(state, str):
            oxide_name = state
            cf = self._conv_factors.get(oxide_name)
            factor = cf[1] if cf else None
            if ctype == "element":
                # ppm → oxide wt%:  wt% = ppm / 10000 * factor
                f = (factor / 10000.0) if factor else 1.0
                return _prettify(oxide_name), f
            # oxide wt% → alternative oxide wt%
            f0 = self._conv_factors.get(col_name, (None, 1.0))[1]
            f1 = factor if factor else f0
            return _prettify(oxide_name), f1 / f0

        # state is True → element ppm
        if col_name in self._conv_factors:
            elem, factor = self._conv_factors[col_name]
            # oxide wt% → ppm:  ppm = wt% / factor * 10000
            return elem, 10000.0 / factor
        return col_name, 1e4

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


class RulesWindow(tk.Toplevel):
    """
    Finestra di editing delle regole di classificazione.
    Sinistra: albero espandibile  gruppo → classificazione → [+ nuova]
    Destra:   tabella  min | elemento | max  per la classificazione selezionata
    """

    _PAD = dict(padx=4, pady=2)

    def __init__(self, app: "GlassApp",
                 view_mode=False, view_sample_idx=None, view_data=None,
                 view_sample_name=None,
                 initial_group=None, initial_cls=None):
        super().__init__(app)
        self.app              = app
        self._view_mode        = view_mode
        self._view_sample_idx  = view_sample_idx
        self._view_data        = view_data
        self._view_sample_name = view_sample_name

        self.title("Classification Rules" if not view_mode
                   else f"Rules — {initial_group}  ›  {initial_cls}")
        self.geometry("900x560")
        self.minsize(700, 400)
        self.configure(bg=APP_BG)
        self.resizable(True, True)

        import copy
        self._rules     = copy.deepcopy(_RULES)
        self._sel_group = None
        self._sel_cls   = None
        self._row_vars  = []

        self._build()

        if view_mode and initial_group and initial_cls:
            self._sel_group = initial_group
            self._sel_cls   = initial_cls
            self._build_right_table()
            self._select_cls_in_tree(initial_group, initial_cls)

        if not view_mode:
            self.grab_set()          # modal (edit only)

    # ─────────────────────────────────────────────────────────────────────────
    #  Layout
    # ─────────────────────────────────────────────────────────────────────────

    def _build(self):
        # ── top pane (left tree + right table) ──────────────────────────────
        pane = tk.PanedWindow(self, orient=tk.HORIZONTAL,
                              bg=APP_BG, sashwidth=5, sashrelief="flat")
        pane.pack(fill=tk.BOTH, expand=True, padx=6, pady=6)

        # ── LEFT: tree ───────────────────────────────────────────────────────
        left = tk.Frame(pane, bg=PANEL_BG)
        pane.add(left, minsize=200, width=240)

        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure("Rules.Treeview",
                        background=PANEL_BG, foreground=TEXT,
                        fieldbackground=PANEL_BG, rowheight=24,
                        font=("Segoe UI", 9))
        style.configure("Rules.Treeview.Heading",
                        background=ACCENT, foreground="white",
                        font=("Segoe UI", 9, "bold"), relief="flat")
        style.map("Rules.Treeview",
                  background=[("selected", ACCENT)],
                  foreground=[("selected", "white")])

        self._tree = ttk.Treeview(left, style="Rules.Treeview",
                                  show="tree", selectmode="browse")
        vsb = ttk.Scrollbar(left, orient="vertical", command=self._tree.yview)
        self._tree.configure(yscrollcommand=vsb.set)
        vsb.pack(side=tk.RIGHT, fill=tk.Y)
        self._tree.pack(fill=tk.BOTH, expand=True)
        self._tree.bind("<<TreeviewSelect>>", self._on_tree_select)

        self._populate_tree()

        # ── RIGHT: constraint table ──────────────────────────────────────────
        self._right = tk.Frame(pane, bg=APP_BG)
        pane.add(self._right, minsize=400)
        self._build_right_placeholder()

        # ── bottom bar ────────────────────────────────────────────────────────
        bot = tk.Frame(self, bg=PANEL_BG, pady=6)
        bot.pack(fill=tk.X, side=tk.BOTTOM)
        # Cancel + Save & Apply (always present)
        tk.Button(bot, text="Cancel",
                  bg=PANEL_BG, fg=TEXT_DIM, relief="flat", cursor="hand2",
                  font=("Segoe UI", 9), command=self.destroy
                  ).pack(side=tk.RIGHT, padx=8)
        tk.Button(bot, text="Save & Apply",
                  bg=ACCENT, fg="white", activebackground="#9a8fff",
                  relief="flat", cursor="hand2",
                  font=("Segoe UI", 9, "bold"), command=self._save_and_apply
                  ).pack(side=tk.RIGHT, padx=4)

        # ── general tolerance (%) — not per-sample, applies to every constraint ──
        tol_frame = tk.Frame(bot, bg=PANEL_BG)
        tol_frame.pack(side=tk.LEFT, padx=(10, 0))
        tk.Label(tol_frame, text="Tolerance:", bg=PANEL_BG, fg=TEXT_DIM,
                 font=("Segoe UI", 8)).pack(side=tk.LEFT)
        self._tolerance_var = tk.StringVar(value=f"{_TOLERANCE_PCT:g}")
        tol_entry = tk.Spinbox(tol_frame, from_=0, to=100, increment=1, width=5,
                               textvariable=self._tolerance_var,
                               bg="#2a2a3e", fg=TEXT, insertbackground=TEXT,
                               relief="flat", font=("Consolas", 9),
                               command=self._on_tolerance_changed)
        tol_entry.pack(side=tk.LEFT, padx=(4, 2))
        tk.Label(tol_frame, text="%  (yellow near-miss band around each min/max)",
                 bg=PANEL_BG, fg=TEXT_DIM, font=("Segoe UI", 8)).pack(side=tk.LEFT)
        tol_entry.bind("<Return>",   lambda _e: self._on_tolerance_changed())
        tol_entry.bind("<FocusOut>", lambda _e: self._on_tolerance_changed())

        if self._view_mode:
            self._sample_label = tk.Label(bot, text=f"Sample: {self._view_sample_name or '?'}",
                                          bg=PANEL_BG, fg=ACCENT,
                                          font=("Segoe UI", 8, "bold"))
            self._sample_label.pack(side=tk.LEFT, padx=10)
        else:
            tk.Label(bot, text="Changes are written to classification_rules.json",
                     bg=PANEL_BG, fg=TEXT_DIM, font=("Segoe UI", 8)
                     ).pack(side=tk.LEFT, padx=10)

    def _current_tolerance(self):
        try:
            return max(0.0, float(self._tolerance_var.get()))
        except (ValueError, AttributeError):
            return _TOLERANCE_PCT

    def _on_tolerance_changed(self):
        """Live feedback: re-tint the already-open actual-value column (view
        mode) as soon as the tolerance changes, without requiring Save & Apply."""
        if self._view_mode and self._sel_group and self._sel_cls:
            self._build_right_table()

    # ─────────────────────────────────────────────────────────────────────────
    #  Left tree
    # ─────────────────────────────────────────────────────────────────────────

    def _populate_tree(self):
        self._tree.delete(*self._tree.get_children())
        for group_name, group_data in self._rules.items():
            if group_name.startswith("__"):
                continue   # reserved keys (e.g. "__tolerance__"), not a classification group
            g_iid = self._tree.insert("", tk.END, text=f"  {group_name}",
                                      open=True,
                                      tags=("group",))
            cls_dict = group_data.get("classifications", {})
            order    = group_data.get("apply_order", list(cls_dict.keys()))
            shown    = list(order) + [k for k in cls_dict if k not in order]
            for cls_name in shown:
                self._tree.insert(g_iid, tk.END,
                                  text=f"    {cls_name}",
                                  tags=("cls", f"grp:{group_name}",
                                        f"cls:{cls_name}"))
            self._tree.insert(g_iid, tk.END,
                               text="    + nuova classificazione",
                               tags=("add_cls", f"grp:{group_name}"))
        self._tree.tag_configure("group",   foreground=ACCENT,
                                 font=("Segoe UI", 9, "bold"))
        self._tree.tag_configure("cls",     foreground=TEXT)
        self._tree.tag_configure("add_cls", foreground=TEXT_DIM,
                                 font=("Segoe UI", 9, "italic"))

    def _select_cls_in_tree(self, group, cls):
        """Select and scroll to a specific classification in the left tree."""
        for g_iid in self._tree.get_children():
            for c_iid in self._tree.get_children(g_iid):
                tags = self._tree.item(c_iid, "tags")
                if ("cls" in tags and
                        f"grp:{group}" in tags and
                        f"cls:{cls}" in tags):
                    self._tree.selection_set(c_iid)
                    self._tree.see(c_iid)
                    return

    def update_view(self, sample_idx, sample_name, group, cls):
        """Update the window in-place for a new sample / classification (view mode)."""
        self._view_sample_idx  = sample_idx
        self._view_sample_name = sample_name
        self.title(f"Rules — {group}  ›  {cls}")
        if hasattr(self, "_sample_label") and self._sample_label.winfo_exists():
            self._sample_label.config(text=f"Sample: {sample_name}")
        self._sel_group = group
        self._sel_cls   = cls
        self._build_right_table()
        # Update tree selection without triggering a second _build_right_table
        self._tree.unbind("<<TreeviewSelect>>")
        self._select_cls_in_tree(group, cls)
        self._tree.bind("<<TreeviewSelect>>", self._on_tree_select)
        self.lift()
        self.focus_force()

    def _on_tree_select(self, _event=None):
        sel = self._tree.selection()
        if not sel:
            return
        iid   = sel[0]
        tags  = self._tree.item(iid, "tags")

        # "+ nuova classificazione"
        if "add_cls" in tags:
            grp = next((t[4:] for t in tags if t.startswith("grp:")), None)
            if grp:
                self._add_classification(grp)
            return

        # leaf classification
        if "cls" in tags:
            grp = next((t[4:] for t in tags if t.startswith("grp:")), None)
            cls = next((t[4:] for t in tags if t.startswith("cls:")), None)
            if grp and cls:
                self._sel_group = grp
                self._sel_cls   = cls
                self._build_right_table()

    # ─────────────────────────────────────────────────────────────────────────
    #  Right panel
    # ─────────────────────────────────────────────────────────────────────────

    def _clear_right(self):
        for w in self._right.winfo_children():
            w.destroy()
        self._row_vars = []

    def _build_right_placeholder(self):
        self._clear_right()
        tk.Label(self._right,
                 text="← seleziona una classificazione",
                 bg=APP_BG, fg=TEXT_DIM,
                 font=("Segoe UI", 11)
                 ).place(relx=0.5, rely=0.5, anchor="center")

    def _build_right_table(self):
        self._clear_right()
        grp = self._sel_group
        cls = self._sel_cls
        constraints = (self._rules.get(grp, {})
                       .get("classifications", {})
                       .get(cls, {})
                       .get("constraints", []))

        # Pre-compute sample slice once (used by _add_constraint_row in view mode)
        self._cached_sample_data = self._view_sample_slice() if self._view_mode else None

        # title
        span = 6 if self._view_mode else 5
        tk.Label(self._right,
                 text=f"{grp}  ›  {cls}",
                 bg=APP_BG, fg=ACCENT,
                 font=("Segoe UI", 10, "bold")
                 ).grid(row=0, column=0, columnspan=span,
                        sticky="w", padx=10, pady=(8, 4))

        # header row: min | elemento | unit | max | (×) | [valore reale in view mode]
        for col, (txt, w) in enumerate([("min", 80), ("elemento", 160), ("unit", 50), ("max", 80)]):
            tk.Label(self._right, text=txt, bg=PANEL_BG, fg=TEXT_DIM,
                     font=("Segoe UI", 8, "bold"), width=w//8, anchor="center"
                     ).grid(row=1, column=col, padx=3, pady=2, sticky="ew")
        tk.Label(self._right, text="", bg=APP_BG, width=3
                 ).grid(row=1, column=4)
        if self._view_mode:
            tk.Label(self._right, text="actual value", bg=PANEL_BG, fg=TEXT_DIM,
                     font=("Segoe UI", 8, "bold"), width=12, anchor="center"
                     ).grid(row=1, column=5, padx=3, pady=2, sticky="ew")

        all_elems = sorted(set(list(_CONV_FACTORS.keys())
                               + [v[0] for v in _CONV_FACTORS.values()]
                               + ["Ce/La", "Sr/CaO"]))
        for r, c in enumerate(constraints):
            self._add_constraint_row(r + 2, c, all_elems)

        add_row = len(constraints) + 2
        tk.Button(self._right, text="+ aggiungi vincolo",
                  bg=PANEL_BG, fg=TEXT_DIM, relief="flat", cursor="hand2",
                  font=("Segoe UI", 8, "italic"),
                  command=lambda: self._add_constraint_row(
                      len(self._row_vars) + 2,
                      {"element": "Na2O", "min": 0.0, "max": 100.0},
                      all_elems, new=True)
                  ).grid(row=add_row, column=0, columnspan=3,
                         sticky="w", padx=8, pady=6)
        self._right.columnconfigure(1, weight=1)

    def _view_sample_slice(self):
        """Single-row data dict for _get_constraint_val (view mode only)."""
        idx = self._view_sample_idx or 0
        s   = {}
        for k, v in (self._view_data or {}).items():
            if isinstance(v, np.ndarray):
                s[k] = v[idx:idx + 1]
            elif isinstance(v, list):
                s[k] = [v[idx]] if idx < len(v) else [np.nan]
            else:
                s[k] = v
        return s

    def _view_actual_value(self, sample_data, elem):
        try:
            val_arr = _get_constraint_val(sample_data, elem, 1)
            return (float(val_arr[0])
                    if len(val_arr) > 0 and not np.isnan(val_arr[0])
                    else None)
        except Exception:
            return None

    @staticmethod
    def _unit_forms(name):
        """(element, [oxides]) for an oxide or element-symbol name that has a
        conversion factor; None for ratios / unknown names."""
        if not name or "/" in name:
            return None
        if name in _CONV_FACTORS:
            elem = _CONV_FACTORS[name][0]
        else:
            elem = name
        oxides = [ox for ox, (el, _) in _CONV_FACTORS.items() if el == elem]
        if not oxides:
            return None
        if name in oxides:   # current oxide first in the menu
            oxides.remove(name)
            oxides.insert(0, name)
        return elem, oxides

    def _default_oxide(self, elem, oxides):
        """Oxide to use when switching an element (ppm) back to wt%: prefer one
        present as a column in the loaded raw data, then ELEM_TO_OXIDES order."""
        data = self.app._data or {}
        for ox in oxides:
            if ox in data:
                return ox
        for ox in ELEM_TO_OXIDES.get(elem, []):
            if ox in oxides:
                return ox
        return oxides[0]

    @staticmethod
    def _convert_rule_value(v, src, dst):
        """Convert a constraint bound between oxide wt% and element ppm forms
        of the same element (also oxide → alternative oxide)."""
        def _to_ppm(x, name):
            return x / _CONV_FACTORS[name][1] * 10000.0 if name in _CONV_FACTORS else x
        ppm = _to_ppm(v, src)
        if dst in _CONV_FACTORS:
            return ppm / 10000.0 * _CONV_FACTORS[dst][1]
        return ppm

    def _add_constraint_row(self, row, constraint, all_elems, new=False):
        """Insert one editable constraint row.
        If new=True: flush current state, append to rules dict, rebuild table.
        """
        if new:
            self._flush_rows_to_rules()
            (self._rules
             .setdefault(self._sel_group, {})
             .setdefault("classifications", {})
             .setdefault(self._sel_cls, {})
             .setdefault("constraints", [])
             .append({"element": constraint.get("element", "Na2O"),
                      "min":     constraint.get("min",     0.0),
                      "max":     constraint.get("max",     100.0)}))
            self._build_right_table()
            return

        min_var  = tk.StringVar(value=str(constraint.get("min", 0)))
        elem_var = tk.StringVar(value=constraint.get("element", "Na2O"))
        max_var  = tk.StringVar(value=str(constraint.get("max", 100)))

        def _unit_for(name):
            if "/" in name:
                return "ratio"
            if self._unit_forms(name) is None:
                return "ppm"
            return ("wt% ⇄" if name in _CONV_FACTORS else "ppm ⇄")

        tk.Entry(self._right, textvariable=min_var, width=9,
                 bg="#2a2a3e", fg=TEXT, insertbackground=TEXT,
                 relief="flat", font=("Consolas", 9)
                 ).grid(row=row, column=0, padx=3, pady=1, sticky="ew")

        ttk.Combobox(self._right, textvariable=elem_var,
                     values=all_elems, width=18, font=("Segoe UI", 9)
                     ).grid(row=row, column=1, padx=3, pady=1, sticky="ew")

        unit_lbl = tk.Label(self._right, text=_unit_for(elem_var.get()),
                            bg=PANEL_BG, fg=TEXT_DIM, cursor="hand2",
                            font=("Segoe UI", 8), anchor="center")
        unit_lbl.grid(row=row, column=2, padx=3, pady=1, sticky="ew")
        elem_var.trace_add("write", lambda *_: unit_lbl.config(text=_unit_for(elem_var.get())))

        # Left-click on the unit: oxide wt% ⇄ element ppm (min/max converted).
        # Right-click: menu with every form (e.g. Fe2O3 / FeO / Fe).
        # The oxide the row last used is remembered so ppm → oxide goes back to it.
        last_oxide = {"name": elem_var.get() if elem_var.get() in _CONV_FACTORS else None}

        def _switch_to(target):
            src = elem_var.get().strip()
            if target == src:
                return
            for var in (min_var, max_var):
                try:
                    v = float(var.get())
                except ValueError:
                    continue
                conv = self._convert_rule_value(v, src, target)
                if conv is not None:
                    var.set(f"{conv:.6g}")
            if target in _CONV_FACTORS:
                last_oxide["name"] = target
            elem_var.set(target)
            # mirror the unit switch in the Raw Data tab
            raw = getattr(self.app, "_raw_tab", None)
            if raw is not None and raw.winfo_exists():
                raw.show_as(target)

        def _toggle_unit(_event=None):
            name  = elem_var.get().strip()
            forms = self._unit_forms(name)
            if forms is None:
                return
            elem, oxides = forms
            if name in _CONV_FACTORS:
                _switch_to(elem)
            else:
                ox = last_oxide["name"]
                if ox not in oxides:
                    ox = self._default_oxide(elem, oxides)
                _switch_to(ox)

        def _unit_menu(event):
            forms = self._unit_forms(elem_var.get().strip())
            if forms is None:
                return
            elem, oxides = forms
            menu = tk.Menu(self, tearoff=0)
            for ox in oxides:
                menu.add_command(label=f"{ox}  (wt%)",
                                 command=lambda o=ox: _switch_to(o))
            menu.add_command(label=f"{elem}  (ppm)",
                             command=lambda: _switch_to(elem))
            menu.tk_popup(event.x_root, event.y_root)

        unit_lbl.bind("<Button-1>", _toggle_unit)
        unit_lbl.bind("<Button-3>", _unit_menu)

        tk.Entry(self._right, textvariable=max_var, width=9,
                 bg="#2a2a3e", fg=TEXT, insertbackground=TEXT,
                 relief="flat", font=("Consolas", 9)
                 ).grid(row=row, column=3, padx=3, pady=1, sticky="ew")

        idx = len(self._row_vars)
        tk.Button(self._right, text="✕", bg=APP_BG, fg=TEXT_DIM,
                  relief="flat", cursor="hand2", font=("Segoe UI", 8),
                  command=lambda i=idx: self._delete_constraint_row(i)
                  ).grid(row=row, column=4, padx=2)

        self._row_vars.append((min_var, elem_var, max_var))

        # Actual-value column (view mode only) — green/yellow/red per constraint_status.
        # Re-evaluated live whenever element / min / max change, so a unit switch
        # shows the raw value in the new unit (e.g. MgO wt% → Mg ppm).
        if self._view_mode and self._cached_sample_data is not None:
            actual_lbl = tk.Label(self._right, font=("Consolas", 9),
                                  anchor="center", padx=8, pady=3)
            actual_lbl.grid(row=row, column=5, padx=2, pady=1, sticky="ew")

            def _refresh_actual(*_):
                if not actual_lbl.winfo_exists():
                    return
                actual = self._view_actual_value(self._cached_sample_data,
                                                 elem_var.get().strip())
                try:
                    lo = float(min_var.get())
                    hi = float(max_var.get())
                    status = constraint_status(actual, lo, hi, self._current_tolerance())
                except ValueError:
                    status = None
                bg, fg = {
                    "green":  ("#163b2a", "#7fcea0"),
                    "yellow": ("#3b3416", "#d9c168"),
                    "red":    ("#3b1616", "#ce8080"),
                }.get(status, (PANEL_BG, TEXT_DIM))
                actual_lbl.config(text=_fmt(actual) if actual is not None else "—",
                                  bg=bg, fg=fg)

            _refresh_actual()
            for var in (elem_var, min_var, max_var):
                var.trace_add("write", _refresh_actual)

    def _delete_constraint_row(self, idx):
        """Remove a constraint row by rebuilding the table."""
        self._flush_rows_to_rules()
        cls_data = (self._rules.get(self._sel_group, {})
                    .get("classifications", {})
                    .get(self._sel_cls, {}))
        constraints = cls_data.get("constraints", [])
        if 0 <= idx < len(constraints):
            constraints.pop(idx)
        self._build_right_table()

    # ─────────────────────────────────────────────────────────────────────────
    #  Add classification
    # ─────────────────────────────────────────────────────────────────────────

    def _add_classification(self, group_name):
        dlg = tk.Toplevel(self)
        dlg.title("Nuova classificazione")
        dlg.configure(bg=APP_BG)
        dlg.resizable(False, False)
        dlg.grab_set()
        tk.Label(dlg, text="Nome:", bg=APP_BG, fg=TEXT,
                 font=("Segoe UI", 9)).grid(row=0, column=0, padx=10, pady=10)
        name_var = tk.StringVar()
        tk.Entry(dlg, textvariable=name_var, bg="#2a2a3e", fg=TEXT,
                 insertbackground=TEXT, font=("Segoe UI", 9), width=24
                 ).grid(row=0, column=1, padx=6)

        def _ok():
            name = name_var.get().strip()
            if not name:
                return
            grp = self._rules.setdefault(group_name, {"classifications": {}, "apply_order": [], "colors": {}})
            if name not in grp["classifications"]:
                grp["classifications"][name] = {"constraints": []}
                grp.setdefault("apply_order", []).append(name)
                grp.setdefault("colors", {})[name] = "#9E9E9E"
            dlg.destroy()
            self._populate_tree()

        tk.Button(dlg, text="OK", bg=ACCENT, fg="white", relief="flat",
                  cursor="hand2", font=("Segoe UI", 9, "bold"),
                  command=_ok).grid(row=1, column=0, columnspan=2, pady=8)
        dlg.bind("<Return>", lambda _: _ok())

    # ─────────────────────────────────────────────────────────────────────────
    #  Save / Apply
    # ─────────────────────────────────────────────────────────────────────────

    def _flush_rows_to_rules(self):
        """Write the current row widgets back into self._rules."""
        if self._sel_group is None or self._sel_cls is None:
            return
        constraints = []
        for min_var, elem_var, max_var in self._row_vars:
            try:
                lo = float(min_var.get())
                hi = float(max_var.get())
            except ValueError:
                continue
            elem = elem_var.get().strip()
            if elem:
                constraints.append({"element": elem, "min": lo, "max": hi})
        (self._rules
         .setdefault(self._sel_group, {})
         .setdefault("classifications", {})
         .setdefault(self._sel_cls, {})
         ["constraints"]) = constraints

    def _save_and_apply(self):
        self._flush_rows_to_rules()
        self._rules["__tolerance__"] = self._current_tolerance()
        # write JSON
        try:
            with open(_RULES_PATH, "w", encoding="utf-8") as f:
                json.dump(self._rules, f, indent=2, ensure_ascii=False)
        except OSError as exc:
            messagebox.showerror("Save error", str(exc), parent=self)
            return
        # reload global rules and reclassify
        global _RULES, _TOLERANCE_PCT
        _RULES = self._rules
        _TOLERANCE_PCT = self._current_tolerance()
        if self.app._data is not None:
            self.app._gl = classify_glass(self.app._data, self.app._n)
            self.app._sl = classify_sand(self.app._data, self.app._n)
            self.app._fl = classify_flux(self.app._data, self.app._n)
            self.app._gd = classify_glass_detail(self.app._data, self.app._n)
            self.app._cl = classify_colourants(self.app._data, self.app._n)
            self.app._dc = classify_decolourants(self.app._data, self.app._n)
            self.app._refresh_plots()
            self.app._rebuild_results_tab()
        self.destroy()


class SettingsWindow(tk.Toplevel):
    """Finestra dei settaggi generali dell'app.

    Per ora contiene il numero massimo di componenti chimici selezionabili per
    la PCA (cap alle colonne attivabili nella tab Raw Data).
    """

    def __init__(self, app, max_components, max_cols=50, on_apply=None):
        super().__init__(app)
        self.app       = app
        self._on_apply = on_apply
        self.title("Settings")
        self.configure(bg=APP_BG)
        self.resizable(False, False)
        self.transient(app)

        pad = {"padx": 16, "pady": 8}
        tk.Label(self, text="General Settings", bg=APP_BG, fg=TEXT,
                 font=("Segoe UI", 12, "bold")).grid(row=0, column=0, columnspan=2,
                                                     sticky="w", **pad)

        tk.Label(self, text="Max PCA components", bg=APP_BG, fg=TEXT,
                 font=("Segoe UI", 10)).grid(row=1, column=0, sticky="w", **pad)
        upper = max(1, int(max_cols))
        self._max_var = tk.IntVar(value=min(max(1, int(max_components)), upper))
        self._spin = tk.Spinbox(self, from_=1, to=upper, width=6,
                                textvariable=self._max_var,
                                font=("Segoe UI", 10),
                                bg=PANEL_BG, fg=TEXT, buttonbackground=PANEL_BG,
                                relief="flat", justify="center")
        self._spin.grid(row=1, column=1, sticky="e", **pad)

        tk.Label(self, text="Limits how many chemical columns can be\n"
                            "selected for PCA in the Raw Data tab.",
                 bg=APP_BG, fg=TEXT_DIM, font=("Segoe UI", 8),
                 justify="left").grid(row=2, column=0, columnspan=2,
                                      sticky="w", padx=16)

        btns = tk.Frame(self, bg=APP_BG)
        btns.grid(row=3, column=0, columnspan=2, sticky="e", padx=12, pady=(12, 14))
        tk.Button(btns, text="Cancel", bg=PANEL_BG, fg=TEXT_DIM, relief="flat",
                  cursor="hand2", font=("Segoe UI", 9),
                  command=self.destroy).pack(side=tk.RIGHT, padx=4)
        tk.Button(btns, text="Apply", bg=ACCENT, fg="white", relief="flat",
                  cursor="hand2", font=("Segoe UI", 9, "bold"),
                  command=self._apply).pack(side=tk.RIGHT, padx=4)

        self.protocol("WM_DELETE_WINDOW", self.destroy)
        self.update_idletasks()
        self.lift()

    def _apply(self):
        try:
            val = int(self._max_var.get())
        except (tk.TclError, ValueError):
            val = self.app._pca_max_components
        if self._on_apply:
            self._on_apply(val)
        self.destroy()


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
        self._class_tab   = None
        self._results_tab = None
        self._raw_tab   = None
        self._gl        = None
        self._sl        = None
        self._fl        = None
        self._gd        = None   # detailed glass classification
        self._cl        = None   # colourants classification
        self._dc        = None   # decolourants/opacifiers classification
        self._cls_fig   = None
        self._cls_ptab  = None
        self._excluded      = set()
        self._conv_factors   = {}   # oxide -> (element, factor)
        self._rules_view_win = None
        # ── PCA settings ──────────────────────────────────────────────────────
        self._pca_max_components = 10     # cap colonne selezionabili (Settings)
        self._pca_cols           = None   # set colonne incluse (None → tutte)
        self._settings_win       = None
        # Per-plot cached unit states (one dict per plot tab 0-6).
        # Preserved across tab navigation and exclusion rebuilds.
        self._plot_col_units = [{} for _ in range(7)]

        self.protocol("WM_DELETE_WINDOW", self._on_close)
        self.report_callback_exception = self._on_tk_error

        self._build_header()
        self._build_drop_zone()

        if HAS_DND:
            self.drop_target_register(DND_FILES)
            self.dnd_bind("<<Drop>>", self._on_drop)

    def _on_tk_error(self, exc, val, tb):
        """Tk callback errors: without a console (frozen .exe) they would be
        silent and leave the progress overlay stuck forever. Log them next to
        the app, drop the overlay and tell the user."""
        import traceback
        text = "".join(traceback.format_exception(exc, val, tb))
        log_path = os.path.join(_APP_DIR, "glassprov_error.log")
        try:
            with open(log_path, "a", encoding="utf-8") as f:
                f.write(f"--- {time.strftime('%Y-%m-%d %H:%M:%S')}  file: {self._file}\n{text}\n")
        except OSError:
            log_path = "(log not writable)"
        try:
            self._hide_progress()
        except Exception:
            pass
        messagebox.showerror("Unexpected error",
                             f"{exc.__name__}: {val}\n\nDetails written to:\n{log_path}")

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

    # ── progress overlay ──────────────────────────────────────────────────────

    def _show_progress(self, msg="Please wait…", steps=0):
        """Overlay a centered progress card. steps=0 → indeterminate."""
        if hasattr(self, "_prog_overlay") and self._prog_overlay.winfo_exists():
            self._prog_overlay.destroy()
        ov = tk.Frame(self, bg="#12121f")
        ov.place(relx=0, rely=0, relwidth=1, relheight=1)
        card = tk.Frame(ov, bg=PANEL_BG, padx=40, pady=28)
        card.place(relx=0.5, rely=0.5, anchor="center")
        self._prog_msg = tk.Label(card, text=msg, bg=PANEL_BG, fg=TEXT,
                                   font=("Segoe UI", 11))
        self._prog_msg.pack(pady=(0, 14))
        mode = "indeterminate" if steps == 0 else "determinate"
        pb = ttk.Progressbar(card, mode=mode, length=380,
                              maximum=max(steps, 1) if steps else 100)
        pb.pack()
        if mode == "indeterminate":
            pb.start(15)
        self._prog_bar     = pb
        self._prog_overlay = ov
        self._prog_overlay.lift()
        self.update_idletasks()

    def _progress_step(self, msg):
        """Advance bar by one step and update the message label."""
        if not (hasattr(self, "_prog_bar") and self._prog_bar.winfo_exists()):
            return
        self._prog_bar.step(1)
        self._prog_msg.config(text=msg)
        self.update_idletasks()

    def _hide_progress(self):
        """Remove the progress overlay."""
        if hasattr(self, "_prog_bar") and self._prog_bar.winfo_exists():
            self._prog_bar.stop()
        if hasattr(self, "_prog_overlay") and self._prog_overlay.winfo_exists():
            self._prog_overlay.destroy()
        self.update_idletasks()

    def _placeholder_tab(self, label):
        f = tk.Frame(self._nb, bg=APP_BG)
        tk.Label(f, text=label, bg=APP_BG, fg=TEXT_DIM,
                 font=("Segoe UI", 12)).place(relx=0.5, rely=0.5, anchor="center")
        return f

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
        self._raw_tab = None   # ricreato più sotto; evita query su widget distrutti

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
        tk.Button(bar, text="Rules",
                  bg=PANEL_BG, fg=ACCENT, relief="flat", cursor="hand2",
                  font=("Segoe UI",9,"bold"), command=self._open_rules_window
                  ).pack(side=tk.RIGHT, padx=4)
        tk.Button(bar, text="Settings",
                  bg=PANEL_BG, fg=ACCENT, relief="flat", cursor="hand2",
                  font=("Segoe UI",9,"bold"), command=self._open_settings_window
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
        self._fl = classify_flux(self._data,  self._n)
        self._gd = classify_glass_detail(self._data, self._n)
        self._cl = classify_colourants(self._data, self._n)
        self._dc = classify_decolourants(self._data, self._n)
        samples  = self._data.get("Sample", [f"S{i+1}" for i in range(self._n)])

        self._update_status()

        # Reset per-plot states only on fresh file load (not on rebuild)
        self._plot_col_units = [{} for _ in range(7)]
        active = np.ones(self._n, dtype=bool)
        cf = self._conv_factors

        # PCA: default = nessuna colonna selezionata (set condiviso con Raw Data)
        self._pca_cols = set()

        self._show_progress("Building Flux plots…", steps=9)
        fig1 = make_flux_figure(self._data, self._n, self._fl, active, self._plot_col_units[0], cf)
        self._progress_step("Building Sand Provenance plots…")
        fig2 = make_sand_figure(self._data, self._n, self._sl, active, self._plot_col_units[1], cf)
        self._progress_step("Building Decolourants plots…")
        fig3 = make_decolourants_figure(self._data, self._n, self._gl, active, self._plot_col_units[2], cf)
        self._progress_step("Building Colourants plots…")
        fig4 = make_colourants_figure(self._data, self._n, self._gl, active, self._plot_col_units[3], cf)
        self._progress_step("Building Recycling plots…")
        fig5 = make_recycling_figure(self._data, self._n, self._gl, active, self._plot_col_units[4], cf)
        self._progress_step("Building REE plots…")
        fig6 = make_ree_figure(self._data, self._n, self._gl, active)
        self._progress_step("Building Multivariate plots…")
        fig7 = self._build_pca_fig(active)
        self._figs = [fig1, fig2, fig3, fig4, fig5, fig6, fig7]

        def _axcb(i):
            return lambda col: self._on_plot_axis_click(i, col)

        pt1 = PlotTab(self._nb, fig1,
                      on_pick=self._select_sample,
                      on_exclude=self._toggle_exclude,
                      on_axis_click=_axcb(0))
        pt2 = PlotTab(self._nb, fig2,
                      on_pick=self._select_sample,
                      on_exclude=self._toggle_exclude,
                      on_axis_click=_axcb(1))
        pt3 = PlotTab(self._nb, fig3,
                      on_pick=self._select_sample,
                      on_exclude=self._toggle_exclude,
                      on_axis_click=_axcb(2))
        pt4 = PlotTab(self._nb, fig4,
                      on_pick=self._select_sample,
                      on_exclude=self._toggle_exclude,
                      on_axis_click=_axcb(3))
        pt5 = PlotTab(self._nb, fig5,
                      on_pick=self._select_sample,
                      on_exclude=self._toggle_exclude,
                      on_axis_click=_axcb(4))
        pt6 = PlotTab(self._nb, fig6, on_axis_click=_axcb(5))
        pt7 = PlotTab(self._nb, fig7, on_axis_click=_axcb(6))
        self._plot_tabs = [pt1, pt2, pt3, pt4, pt5, pt6, pt7]

        # ── Classification tab: grafici diagnostici diretti ──────────────────
        self._progress_step("Building Classification plots…")
        fig_cls = make_classification_figure(
            self._data, self._n, self._gd, active,
            self._plot_col_units[0], cf)
        self._cls_fig  = fig_cls
        self._progress_step("Assembling interface…")
        self._cls_ptab = PlotTab(self._nb, fig_cls,
                                 on_pick=self._select_sample,
                                 on_exclude=self._toggle_exclude,
                                 on_axis_click=lambda col: self._on_cls_axis_click(col))

        self._raw_tab = RawDataTab(self._nb, self._data, self._n, samples,
                                   on_reactivate=self._toggle_exclude,
                                   on_toggle_multi=self._toggle_exclude_multi,
                                   on_select=self._select_from_table,
                                   on_select_multi=self._select_multi_from_table,
                                   on_unit_toggle=None,
                                   conv_factors=self._conv_factors,
                                   pca_cols=self._pca_cols,
                                   on_pca_col_toggle=self._toggle_pca_col)

        # ── Results tab: riepilogo di tutte le classificazioni ────────────────
        self._results_tab = ResultsTab(
            self._nb, samples,
            self._gd, self._fl, self._sl, self._gl,
            colourants_lbl=self._cl,
            decolourants_lbl=self._dc,
            on_reactivate=self._toggle_exclude,
            on_toggle_multi=self._toggle_exclude_multi,
            on_select=self._select_from_table,
            on_select_multi=self._select_multi_from_table,
            data=self._data,
            conv_factors=self._conv_factors,
            on_open_rules_view=self._open_rules_view_for_sample)

        self._hide_progress()

        self._nb.add(self._raw_tab,   text="  Raw Data  ")
        self._nb.add(self._cls_ptab,  text="  Classification  ")
        self._nb.add(pt1,             text="  Flux  ")
        self._nb.add(pt2,             text="  Sand Provenance  ")
        self._nb.add(pt3,             text="  Decolourants and Opacifiers  ")
        self._nb.add(pt4,             text="  Colourants  ")
        self._nb.add(pt5,             text="  Recycling  ")
        self._nb.add(pt6,             text="  Rare Earth Elements (REE)  ")
        self._nb.add(pt7,             text="  Multivariate Statistics (PCA)  ")
        self._nb.add(self._results_tab, text="  Results  ")

    # ── exclusion management ──────────────────────────────────────────────────

    _FLUX_COLS = {"Na2O","K2O","MgO","CaO","P2O5"}
    _SAND_COLS = {"Al2O3","TiO2","SiO2","Fe2O3","MnO","MgO","CaO"}

    def _on_tab_changed(self, *_):
        idx = self._nb.index("current")
        if idx == 1 and self._cls_ptab:
            self._cls_ptab.canvas.draw()
        elif self._plot_tabs and 2 <= idx <= 8:
            # La tab PCA (idx 8) viene ricalcolata in base a colonne/righe selezionate
            if idx == 8:
                self._rebuild_pca()
            self._plot_tabs[idx - 2].canvas.draw()

    def _on_raw_unit_toggle(self, *_):
        pass   # Raw Data conversions are local-only — no propagation to plots

    # ── PCA / multivariate ────────────────────────────────────────────────────

    def _pca_active_mask(self, active=None):
        """Righe da usare nella PCA.

        - parte dai campioni non esclusi;
        - se in Raw Data ci sono righe evidenziate (selezione esplicita), usa solo
          quelle (intersecate con i non esclusi); altrimenti tutti i non esclusi.
        """
        if active is None:
            active = np.ones(self._n, dtype=bool)
            for i in self._excluded:
                active[i] = False
        sel = self._raw_tab.get_selected_indices() if self._raw_tab else []
        if sel:
            mask = np.zeros(self._n, dtype=bool)
            for i in sel:
                if 0 <= i < self._n and active[i]:
                    mask[i] = True
            if mask.any():
                return mask
        return active

    def _pca_columns(self):
        """Colonne incluse nella PCA, in ordine, troncate al cap max-componenti."""
        if self._pca_cols is None:
            cols = [c for c in self._data
                    if c != "Sample" and isinstance(self._data[c], np.ndarray)]
        else:
            cols = [c for c in self._data if c in self._pca_cols
                    and isinstance(self._data[c], np.ndarray)]
        return cols[:self._pca_max_components]

    def _build_pca_fig(self, active=None):
        return make_multivariate_figure(
            self._data, self._n, self._pca_columns(),
            self._pca_active_mask(active), self._pca_max_components,
            labels=self._gd, cmap=DETAIL_COLORS)

    def _rebuild_pca(self):
        """Ricostruisce solo la figura PCA in base a colonne/righe correnti."""
        if not self._plot_tabs or self._data is None or len(self._figs) < 7:
            return
        plt.close(self._figs[6])
        fig = self._build_pca_fig()
        self._figs[6] = fig
        self._plot_tabs[6].replace_figure(fig)

    def _toggle_pca_col(self, col):
        """Include/escludi una colonna dalla PCA (click sull'header in Raw Data)."""
        if self._pca_cols is None:
            self._pca_cols = set()
        if col in self._pca_cols:
            self._pca_cols.discard(col)
        else:
            if len(self._pca_cols) >= self._pca_max_components:
                self.bell()
                messagebox.showinfo(
                    "PCA components",
                    f"Maximum {self._pca_max_components} components selected.\n"
                    f"Raise the limit in Settings or deselect another column first.",
                    parent=self)
                return
            self._pca_cols.add(col)
        if self._raw_tab:
            self._raw_tab.refresh_pca_heading(col)
        if self._nb.index("current") == 8:
            self._rebuild_pca()

    def _apply_pca_max(self, new_max):
        """Applica il nuovo cap di componenti dalla finestra Settings."""
        new_max = max(1, int(new_max))
        self._pca_max_components = new_max
        # se ci sono più colonne selezionate del nuovo cap, ne tronca l'eccesso
        if self._pca_cols is not None:
            ordered = [c for c in self._data if c in self._pca_cols]
            if len(ordered) > new_max:
                self._pca_cols = set(ordered[:new_max])
        if self._raw_tab:
            self._raw_tab._pca_cols = self._pca_cols
            self._raw_tab.refresh_pca_heading()
        if self._data is not None and self._nb is not None and \
                self._nb.index("current") == 8:
            self._rebuild_pca()

    def _open_settings_window(self):
        if self._settings_win is not None and self._settings_win.winfo_exists():
            self._settings_win.lift()
            return
        ncols = sum(1 for c in (self._data or {})
                    if c != "Sample" and isinstance(self._data[c], np.ndarray))
        self._settings_win = SettingsWindow(
            self, self._pca_max_components,
            max_cols=ncols if ncols else 50,
            on_apply=self._apply_pca_max)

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

    # ── per-plot axis unit conversion ─────────────────────────────────────────

    def _on_plot_axis_click(self, plot_idx: int, col_name: str):
        """User clicked an axis-label button → cycle unit, rebuild only that plot."""
        cu = self._plot_col_units[plot_idx]
        ctype, related = _col_type(col_name, self._conv_factors)
        if ctype == "oxide":
            states = _OXIDE_CYCLES.get(col_name, _DEFAULT_CYCLE)
            default = False
        elif ctype == "element":
            # Elements default to ppm (True); cycle starts there
            states = _ELEM_CYCLES_PLOT.get(col_name, (True, related))
            default = True
        else:
            states = _DEFAULT_CYCLE
            default = False
        # current state: use actual display default if not yet set
        current = cu.get(col_name)
        if current is None:
            current = default
        try:
            idx = list(states).index(current)
        except ValueError:
            idx = -1
        cu[col_name] = states[(idx + 1) % len(states)]
        self.after(0, lambda: self._rebuild_plot(plot_idx))

    def _rebuild_plot(self, plot_idx: int):
        """Rebuild a single figure using its cached col_units; replace in-place."""
        if not self._plot_tabs or plot_idx >= len(self._plot_tabs):
            return
        active = np.ones(self._n, dtype=bool)
        for i in self._excluded:
            active[i] = False
        cu = self._plot_col_units[plot_idx]
        cf = self._conv_factors
        plt.close(self._figs[plot_idx])
        # Each maker captures its own variables to avoid closure issues
        if   plot_idx == 0: new_fig = make_flux_figure(self._data, self._n, self._fl, active, cu, cf)
        elif plot_idx == 1: new_fig = make_sand_figure(self._data, self._n, self._sl, active, cu, cf)
        elif plot_idx == 2: new_fig = make_decolourants_figure(self._data, self._n, self._gl, active, cu, cf)
        elif plot_idx == 3: new_fig = make_colourants_figure(self._data, self._n, self._gl, active, cu, cf)
        elif plot_idx == 4: new_fig = make_recycling_figure(self._data, self._n, self._gl, active, cu, cf)
        elif plot_idx == 5: new_fig = make_ree_figure(self._data, self._n, self._gl, active)
        elif plot_idx == 6: new_fig = self._build_pca_fig()
        else: return
        self._figs[plot_idx] = new_fig
        self._plot_tabs[plot_idx].replace_figure(new_fig)

    def _on_cls_axis_click(self, col_name: str):
        """Cycle axis unit in the Classification diagnostic plots."""
        cu = self._plot_col_units[0]   # usa il primo slot come cache per i cls plots
        ctype, related = _col_type(col_name, self._conv_factors)
        if ctype == "oxide":
            states = _OXIDE_CYCLES.get(col_name, _DEFAULT_CYCLE)
            default = False
        elif ctype == "element":
            states = _ELEM_CYCLES_PLOT.get(col_name, (True, related))
            default = True
        else:
            states = _DEFAULT_CYCLE
            default = False
        current = cu.get(col_name)
        if current is None:
            current = default
        try:
            idx = list(states).index(current)
        except ValueError:
            idx = -1
        cu[col_name] = states[(idx + 1) % len(states)]
        self.after(0, self._rebuild_cls_plot)

    def _rebuild_cls_plot(self):
        """Rebuild the classification diagnostic figure."""
        if not self._cls_ptab or not self._data:
            return
        active = np.ones(self._n, dtype=bool)
        for i in self._excluded:
            active[i] = False
        plt.close(self._cls_fig)
        self._cls_fig = make_classification_figure(
            self._data, self._n, self._gd, active,
            self._plot_col_units[0], self._conv_factors)
        self._cls_ptab.replace_figure(self._cls_fig)

    def _refresh_plots(self, preserve_tab=False):
        """Rebuild figures with current exclusion set; update table row tags."""
        current_tab = self._nb.index("current") if preserve_tab else None

        active = np.ones(self._n, dtype=bool)
        for i in self._excluded:
            active[i] = False

        for fig in self._figs:
            plt.close(fig)

        cf = self._conv_factors
        cu = self._plot_col_units   # per-plot cached unit states

        self._show_progress("Refreshing Flux plots…", steps=8)
        fig1 = make_flux_figure(self._data, self._n, self._fl, active, cu[0], cf)
        self._progress_step("Refreshing Sand Provenance plots…")
        fig2 = make_sand_figure(self._data, self._n, self._sl, active, cu[1], cf)
        self._progress_step("Refreshing Decolourants plots…")
        fig3 = make_decolourants_figure(self._data, self._n, self._gl, active, cu[2], cf)
        self._progress_step("Refreshing Colourants plots…")
        fig4 = make_colourants_figure(self._data, self._n, self._gl, active, cu[3], cf)
        self._progress_step("Refreshing Recycling plots…")
        fig5 = make_recycling_figure(self._data, self._n, self._gl, active, cu[4], cf)
        self._progress_step("Refreshing REE plots…")
        fig6 = make_ree_figure(self._data, self._n, self._gl, active)
        self._progress_step("Refreshing Multivariate plots…")
        fig7 = self._build_pca_fig(active)

        self._figs = [fig1, fig2, fig3, fig4, fig5, fig6, fig7]

        self._plot_tabs[0].replace_figure(fig1)
        self._plot_tabs[1].replace_figure(fig2)
        self._plot_tabs[2].replace_figure(fig3)
        self._plot_tabs[3].replace_figure(fig4)
        self._plot_tabs[4].replace_figure(fig5)
        self._plot_tabs[5].replace_figure(fig6)
        self._plot_tabs[6].replace_figure(fig7)

        # Rebuild classification diagnostic plot
        if self._cls_ptab and self._gd is not None:
            self._progress_step("Refreshing Classification plots…")
            plt.close(self._cls_fig)
            self._cls_fig = make_classification_figure(
                self._data, self._n, self._gd, active,
                self._plot_col_units[0], cf)
            self._cls_ptab.replace_figure(self._cls_fig)

        self._hide_progress()

        if self._results_tab:
            self._results_tab.update_exclusions(self._excluded)
        if self._raw_tab:
            self._raw_tab.update_exclusions(self._excluded)

        self.update_idletasks()

        if current_tab is not None:
            self._nb.select(current_tab)

        cur = self._nb.index("current")
        if 2 <= cur <= 8:
            self._plot_tabs[cur - 2].canvas.draw()

        self._update_status()

    # ── selection (left-click) ────────────────────────────────────────────────

    def _select_from_table(self, idx):
        """Table row click: highlight dots in plots, sync results table. No tab switch."""
        for pt in self._plot_tabs:
            pt.highlight_sample(idx)
        if self._cls_ptab:
            self._cls_ptab.highlight_sample(idx)
        if self._results_tab:
            self._results_tab.select_by_index(idx)
        if self._raw_tab:
            self._raw_tab.select_by_index(idx)

    def _select_multi_from_table(self, indices):
        for pt in self._plot_tabs:
            pt.highlight_samples(indices)
        if self._cls_ptab:
            self._cls_ptab.highlight_samples(indices)
        if self._results_tab:
            self._results_tab.select_by_indices(indices)
        if self._raw_tab:
            self._raw_tab.select_by_indices(indices)

    def _select_sample(self, sample_idx):
        for pt in self._plot_tabs:
            pt.highlight_sample(sample_idx)
        if self._cls_ptab:
            self._cls_ptab.highlight_sample(sample_idx)
        if self._results_tab:
            self._results_tab.select_by_index(sample_idx)
        if self._raw_tab:
            self._raw_tab.select_by_index(sample_idx)
        # Switch to Results tab to show classification
        if self._nb.index("current") in (1, 2, 3, 4, 5, 6):
            self._nb.select(self._results_tab)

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
        # Defer: loading inside the OLE drop callback keeps Explorer waiting on
        # the drag and can stall the window mid-build.
        self.after(50, lambda p=path: self._load_file(p))
        return event.action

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
        self._show_progress(f"Reading {os.path.basename(path)}…", steps=0)
        try:
            data, n = load_data(path)
        except Exception as exc:
            self._hide_progress()
            messagebox.showerror("Load error", str(exc))
            self._status.config(text="Error loading file")
            return
        self._hide_progress()
        self._data         = data
        self._n            = n
        self._file         = path
        self._conv_factors = load_conv_factors(path)
        load_rules()
        self._drop_frame.pack_forget()
        self._build_analysis_view()

    def _rebuild_results_tab(self):
        """Rebuild the Results tab after a rules/tolerance change so the
        displayed labels and per-cell green/yellow/gray status reflect it."""
        if self._results_tab is None or self._data is None:
            return
        try:
            idx = self._nb.index(self._results_tab)
        except tk.TclError:
            idx = None
        was_current = idx is not None and self._nb.select() == str(self._results_tab)
        old = self._results_tab
        samples = list(self._data.get("Sample", []))
        new_tab = ResultsTab(
            self._nb, samples,
            self._gd, self._fl, self._sl, self._gl,
            colourants_lbl=self._cl,
            decolourants_lbl=self._dc,
            on_reactivate=self._toggle_exclude,
            on_toggle_multi=self._toggle_exclude_multi,
            on_select=self._select_from_table,
            on_select_multi=self._select_multi_from_table,
            data=self._data,
            conv_factors=self._conv_factors,
            on_open_rules_view=self._open_rules_view_for_sample)
        new_tab.update_exclusions(self._excluded)
        self._results_tab = new_tab
        if idx is not None:
            self._nb.forget(old)
            # ttk rejects an insert index equal to the tab count; use "end"
            pos = idx if idx < self._nb.index("end") else "end"
            self._nb.insert(pos, new_tab, text="  Results  ")
            if was_current:
                self._nb.select(new_tab)
        old.destroy()

    def _open_rules_window(self):
        RulesWindow(self)

    def _open_rules_view_for_sample(self, group, cls, sample_idx, sample_name):
        if (self._rules_view_win is not None and
                self._rules_view_win.winfo_exists()):
            self._rules_view_win.update_view(sample_idx, sample_name, group, cls)
        else:
            self._rules_view_win = RulesWindow(
                self,
                view_mode=True,
                view_sample_idx=sample_idx,
                view_data=self._data,
                view_sample_name=sample_name,
                initial_group=group,
                initial_cls=cls)

    def _on_close(self):
        plt.close("all")
        self.destroy()

    def _export_csv(self):
        if not self._results_tab:
            return
        path = filedialog.asksaveasfilename(
            defaultextension=".csv",
            filetypes=[("CSV","*.csv")],
            initialfile=os.path.splitext(os.path.basename(self._file))[0]
                        + "_classification.csv")
        if path:
            self._results_tab.export_csv(path)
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
