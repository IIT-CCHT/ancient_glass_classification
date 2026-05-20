#!/usr/bin/env python3
"""
Ancient Glass Geochemical Analysis Tool
========================================
Reads elemental composition data (CSV or XLSX), generates diagnostic
scatter and ternary plots for flux and sand provenance, and classifies
each sample.

Column convention (same as Aquileia.csv / LA-ICP-MS output):
  - Major elements (Si, Na, Al, K, Ca, Mg, Fe, Ti, P, Mn, Cr) are stored as
    OXIDE wt% under the element symbol (e.g. column "Si" = SiO2 wt%).
  - Trace elements (Sr, Zr, Cu, Pb, Co, Sb, Ce, La, …) are stored as
    ELEMENTAL wt%; multiply × 10 000 to get ppm.

Usage:
    python glass_analysis.py                     # auto-detects first CSV/XLSX
    python glass_analysis.py Aquileia.csv
    python glass_analysis.py Aquileia.xlsx --save --out-dir ./output
"""

import sys, os, csv, zipfile, argparse, warnings
import xml.etree.ElementTree as ET
import numpy as np
import matplotlib
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches

warnings.filterwarnings("ignore")
matplotlib.rcParams.update({"font.size": 8, "axes.titlesize": 9,
                             "figure.facecolor": "white"})

# ── Colour maps ───────────────────────────────────────────────────────────────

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

# ── Column aliases (oxide name → element symbol used in the file) ─────────────

OXIDE_TO_ELEM = {
    "SiO2":  "Si",
    "Na2O":  "Na",
    "Al2O3": "Al",
    "K2O":   "K",
    "CaO":   "Ca",
    "MgO":   "Mg",
    "Fe2O3": "Fe",
    "FeO":   "Fe",
    "TiO2":  "Ti",
    "P2O5":  "P",
    "MnO":   "Mn",
    "Cr2O3": "Cr",
}

# ── Data loading ──────────────────────────────────────────────────────────────

def _xlsx_rows(path):
    """Parse XLSX to list-of-lists without external dependencies."""
    with zipfile.ZipFile(path) as z:
        NS = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
        shared = []
        with z.open("xl/sharedStrings.xml") as f:
            root = ET.parse(f).getroot()
            for si in root.findall(f"{{{NS}}}si"):
                shared.append("".join(
                    t.text or "" for t in si.findall(f".//{{{NS}}}t")))
        rows = []
        with z.open("xl/worksheets/sheet1.xml") as f:
            root = ET.parse(f).getroot()
            for row in root.findall(f".//{{{NS}}}row"):
                rd = []
                for cell in row.findall(f"{{{NS}}}c"):
                    t = cell.get("t", "")
                    v = cell.find(f"{{{NS}}}v")
                    rd.append(shared[int(v.text)] if (v is not None and v.text and t == "s")
                              else (v.text if (v is not None and v.text) else ""))
                rows.append(rd)
    return rows


def load_data(path):
    """
    Returns (data_dict, n_samples).
    data_dict maps column name → np.ndarray (float) or list (str for Sample).
    """
    ext = os.path.splitext(path)[1].lower()
    if ext == ".csv":
        with open(path, newline="", encoding="utf-8-sig") as f:
            rows = list(csv.reader(f))
    elif ext in (".xlsx", ".xls"):
        try:
            import pandas as pd
            df = pd.read_excel(path).fillna("")
            rows = [list(df.columns)] + [[str(v) for v in r] for r in df.values.tolist()]
        except ImportError:
            rows = _xlsx_rows(path)
    else:
        raise ValueError(f"Unsupported extension: {ext}")

    if not rows:
        raise ValueError("Empty file")

    headers = rows[0]
    ncols   = len(headers)
    raw     = {h: [] for h in headers}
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
                    arr.append(float(v) if v not in ("", None) else np.nan)
                except (ValueError, TypeError):
                    arr.append(np.nan)
            data[h] = np.array(arr, dtype=float)

    n = len(rows) - 1
    return data, n


def gcol(data, name, n):
    """Return wt% array for oxide or element name; zeros if missing."""
    if name in data and isinstance(data[name], np.ndarray):
        return np.nan_to_num(data[name].copy(), nan=0.0)
    alias = OXIDE_TO_ELEM.get(name)
    if alias and alias in data and isinstance(data[alias], np.ndarray):
        return np.nan_to_num(data[alias].copy(), nan=0.0)
    return np.zeros(n)


def gppm(data, elem, n):
    """Return trace element as ppm (wt% × 10 000)."""
    return gcol(data, elem, n) * 10_000


# ── Classification ────────────────────────────────────────────────────────────

def classify_glass(data, n):
    """
    Egypt:     MnO < 0.1 %  AND Sb > 30 ppm AND Cu/Pb/Co all < 0.01 %
    Palestine: MnO > 0.1 %  AND Sb < 30 ppm AND Cu/Pb/Co all < 0.01 %
    Secondary: MnO > 0.1 %  AND Sb > 30 ppm (colorant thresholds may vary)
    """
    MnO = gcol(data, "MnO",  n)
    Sb  = gppm(data, "Sb",   n)   # ppm
    Cu  = gcol(data, "Cu",   n)   # wt%
    Pb  = gcol(data, "Pb",   n)   # wt%
    Co  = gcol(data, "Co",   n)   # wt%

    low_col  = (Cu < 0.01) & (Pb < 0.01) & (Co < 0.01)
    egypt    = (MnO < 0.1) & (Sb > 30)  & low_col
    palest   = (MnO > 0.1) & (Sb < 30)  & low_col
    secondary= (MnO > 0.1) & (Sb > 30)

    labels = np.full(n, "Unknown", dtype=object)
    labels[secondary] = "Secondary"
    labels[egypt]     = "Egypt"
    labels[palest]    = "Palestine"
    return labels


def classify_sand(data, n):
    """
    Syro-Palestinian:      Al2O3 > 2 %,  TiO2 < 0.10 %, Zr <  80 ppm
    Egypt sand:            Al2O3 > 2 %,  TiO2 > 0.25 %, Zr > 190 ppm
    Alexandria:            Al2O3 < 0.3%, TiO2 < 0.30 %, Zr <  20 ppm
    Apulia/Basilicata:     Al2O3 < 2 %,  TiO2 < 0.10 %, Zr <  80 ppm
    Mediterranean coastal: Sr > 250 ppm, Zr < 110 ppm   (fallback)
    Inland sand:           Sr < 250 ppm, Zr > 110 ppm   (fallback)
    """
    Al2O3 = gcol(data, "Al2O3", n)
    TiO2  = gcol(data, "TiO2",  n)
    Zr    = gppm(data, "Zr",    n)
    Sr    = gppm(data, "Sr",    n)

    syro  = (Al2O3 > 2)   & (TiO2 < 0.10) & (Zr <  80)
    egypt = (Al2O3 > 2)   & (TiO2 > 0.25) & (Zr > 190)
    alex  = (Al2O3 < 0.3) & (TiO2 < 0.30) & (Zr <  20)
    apul  = (Al2O3 < 2)   & (TiO2 < 0.10) & (Zr <  80) & ~syro & ~alex
    coast = (Sr > 250)    & (Zr < 110)    & ~syro & ~egypt & ~alex & ~apul
    inland= (Sr < 250)    & (Zr > 110)    & ~syro & ~egypt & ~alex & ~apul

    labels = np.full(n, "Unknown", dtype=object)
    labels[coast]  = "Mediterranean coastal"
    labels[inland] = "Inland sand"
    labels[apul]   = "Apulia/Basilicata"
    labels[alex]   = "Alexandria"
    labels[syro]   = "Syro-Palestinian"
    labels[egypt]  = "Egypt sand"
    return labels


# ── Plot helpers ──────────────────────────────────────────────────────────────

def _legend_handles(labels, cmap):
    seen = {}
    for lb in labels:
        if lb not in seen:
            seen[lb] = mpatches.Patch(color=cmap.get(lb, "#777"), label=lb)
    return list(seen.values())


def scatter(ax, x, y, labels, cmap, xlabel, ylabel, title):
    """Scatter plot coloured by provenance label."""
    for lb in np.unique(labels):
        m = labels == lb
        xm = np.where(np.isfinite(x[m]), x[m], np.nan)
        ym = np.where(np.isfinite(y[m]), y[m], np.nan)
        ax.scatter(xm, ym,
                   c=cmap.get(lb, "#777"), edgecolors="k",
                   linewidths=0.35, s=50, alpha=0.88, label=lb)
    ax.set_xlabel(xlabel, fontsize=8)
    ax.set_ylabel(ylabel, fontsize=8)
    ax.set_title(title, fontsize=9, fontweight="bold")
    ax.grid(True, ls="--", alpha=0.35, lw=0.5)
    ax.legend(handles=_legend_handles(labels, cmap),
              fontsize=7, markerscale=0.85, framealpha=0.7)


# ── Ternary diagram ───────────────────────────────────────────────────────────

def _t2c(a_pct, b_pct, c_pct):
    """
    Ternary → Cartesian.
      a = bottom-left vertex
      b = bottom-right vertex
      c = top vertex
    All inputs are percentages (0–100).  Output: (x, y) Cartesian.
    """
    tot = a_pct + b_pct + c_pct
    with np.errstate(invalid="ignore", divide="ignore"):
        x = np.where(tot > 0, (2 * b_pct + c_pct) / (2 * tot), np.nan)
        y = np.where(tot > 0, np.sqrt(3) / 2 * c_pct / tot, np.nan)
    return x, y


def _t2c_s(a, b, c):
    """Scalar wrapper of _t2c."""
    x, y = _t2c(np.array([a]), np.array([b]), np.array([c]))
    return float(x[0]), float(y[0])


def draw_ternary_frame(ax, lbl_a, lbl_b, lbl_c):
    """Draw triangle, grid, tick labels, axis labels."""
    H = np.sqrt(3) / 2
    ax.set_aspect("equal")
    ax.axis("off")

    # Outer triangle
    tri = plt.Polygon([[0, 0], [1, 0], [0.5, H]],
                      fill=False, edgecolor="black", lw=1.3, zorder=5)
    ax.add_patch(tri)

    # Internal grid lines every 20 %
    for t in (20, 40, 60, 80):
        r = 100 - t
        # constant a lines  (a = t%)
        x1, y1 = _t2c_s(t, r, 0)
        x2, y2 = _t2c_s(t, 0, r)
        ax.plot([x1, x2], [y1, y2], color="#cccccc", lw=0.5, zorder=1)
        # constant b lines  (b = t%)
        x1, y1 = _t2c_s(r, t, 0)
        x2, y2 = _t2c_s(0, t, r)
        ax.plot([x1, x2], [y1, y2], color="#cccccc", lw=0.5, zorder=1)
        # constant c lines  (c = t%)
        x1, y1 = _t2c_s(r, 0, t)
        x2, y2 = _t2c_s(0, r, t)
        ax.plot([x1, x2], [y1, y2], color="#cccccc", lw=0.5, zorder=1)

    # Tick labels
    for t in (20, 40, 60, 80):
        r = 100 - t
        # a ticks on left edge
        x, y = _t2c_s(t, 0, r)
        ax.text(x - 0.03, y,      str(t), ha="right",  va="center", fontsize=6, color="gray")
        # b ticks on bottom edge
        x, y = _t2c_s(r, t, 0)
        ax.text(x,        y - 0.04, str(t), ha="center", va="top",    fontsize=6, color="gray")
        # c ticks on right edge
        x, y = _t2c_s(0, r, t)
        ax.text(x + 0.03, y,      str(t), ha="left",   va="center", fontsize=6, color="gray")

    # Axis labels
    ax.text(-0.07, -0.06, lbl_a, ha="center", va="top",    fontsize=8, fontweight="bold")
    ax.text( 1.07, -0.06, lbl_b, ha="center", va="top",    fontsize=8, fontweight="bold")
    ax.text( 0.50, H+0.07, lbl_c, ha="center", va="bottom", fontsize=8, fontweight="bold")

    ax.set_xlim(-0.22, 1.22)
    ax.set_ylim(-0.18, H + 0.22)


def ternary_scatter(ax, a, b, c, labels, cmap, lbl_a, lbl_b, lbl_c, title):
    """Draw a ternary scatter plot."""
    draw_ternary_frame(ax, lbl_a, lbl_b, lbl_c)
    ax.set_title(title, fontsize=9, fontweight="bold", pad=20)

    tot = a + b + c
    with np.errstate(invalid="ignore"):
        a_n = np.where(tot > 0, a / tot * 100, np.nan)
        b_n = np.where(tot > 0, b / tot * 100, np.nan)
        c_n = np.where(tot > 0, c / tot * 100, np.nan)

    for lb in np.unique(labels):
        m     = labels == lb
        am, bm, cm = a_n[m], b_n[m], c_n[m]
        valid = np.isfinite(am) & np.isfinite(bm) & np.isfinite(cm)
        if not valid.any():
            continue
        xc, yc = _t2c(am[valid], bm[valid], cm[valid])
        ax.scatter(xc, yc,
                   c=cmap.get(lb, "#777"), edgecolors="k",
                   linewidths=0.35, s=50, alpha=0.88, label=lb, zorder=3)

    ax.legend(handles=_legend_handles(labels, cmap),
              fontsize=7, loc="lower right",
              bbox_to_anchor=(1.08, -0.04), framealpha=0.7)


# ── Figure builders ───────────────────────────────────────────────────────────

def build_flux_fig(data, n, glass_labels):
    """5 flux plots (4 scatter + 1 ternary) coloured by glass provenance."""
    Na2O = gcol(data, "Na2O", n)
    K2O  = gcol(data, "K2O",  n)
    MgO  = gcol(data, "MgO",  n)
    CaO  = gcol(data, "CaO",  n)
    P2O5 = gcol(data, "P2O5", n)
    NaK  = Na2O + K2O
    KMg  = K2O  + MgO

    fig, axes = plt.subplots(2, 3, figsize=(16, 10))
    fig.suptitle("Flux Plots  —  Glass Provenance Classification",
                 fontsize=12, fontweight="bold")
    cm = GLASS_COLORS

    scatter(axes[0, 0], MgO,  K2O,  glass_labels, cm,
            "MgO (wt%)",  "K₂O (wt%)",       "MgO vs K₂O")
    scatter(axes[0, 1], Na2O, K2O,  glass_labels, cm,
            "Na₂O (wt%)", "K₂O (wt%)",       "Na₂O vs K₂O")
    scatter(axes[0, 2], Na2O, NaK,  glass_labels, cm,
            "Na₂O (wt%)", "Na₂O + K₂O (wt%)", "Na₂O vs Na₂O+K₂O")
    scatter(axes[1, 0], K2O,  P2O5, glass_labels, cm,
            "K₂O (wt%)",  "P₂O₅ (wt%)",     "K₂O vs P₂O₅")
    ternary_scatter(axes[1, 1], Na2O, CaO, KMg,
                    glass_labels, cm,
                    "Na₂O", "CaO", "K₂O+MgO",
                    "Na₂O – CaO – K₂O+MgO")
    axes[1, 2].axis("off")

    plt.tight_layout(rect=[0, 0, 1, 0.97])
    return fig


def build_sand_fig(data, n, sand_labels):
    """5 sand plots (4 scatter + 1 ternary) coloured by sand provenance."""
    Al2O3 = gcol(data, "Al2O3", n)
    TiO2  = gcol(data, "TiO2",  n)
    SiO2  = gcol(data, "SiO2",  n)
    MgO   = gcol(data, "MgO",   n)
    Fe2O3 = gcol(data, "Fe2O3", n)
    CaO   = gcol(data, "CaO",   n)
    MnO   = gcol(data, "MnO",   n)
    Sr    = gppm(data, "Sr",    n)
    Zr    = gppm(data, "Zr",    n)
    Ce    = gppm(data, "Ce",    n)
    La    = gppm(data, "La",    n)

    with np.errstate(divide="ignore", invalid="ignore"):
        Sr_CaO  = np.where(CaO   > 0, Sr  / CaO,   np.nan)
        Ce_La   = np.where(La    > 0, Ce  / La,     np.nan)
        Zr_SiO2 = np.where(SiO2  > 0, Zr  / SiO2,  np.nan)
        Al_Si   = np.where(SiO2  > 0, Al2O3 / SiO2, np.nan)
        Ti_Al   = np.where(Al2O3 > 0, TiO2  / Al2O3, np.nan)
        MgFe    = np.where(Fe2O3 > 0, (MgO / Fe2O3) * 0.1, np.nan)

    fig, axes = plt.subplots(2, 3, figsize=(17, 10))
    fig.suptitle("Sand Provenance Plots",
                 fontsize=12, fontweight="bold")
    cm = SAND_COLORS

    scatter(axes[0, 0], Sr,      CaO,    sand_labels, cm,
            "Sr (ppm)", "CaO (wt%)",         "Sr vs CaO")
    scatter(axes[0, 1], Sr,      Zr,     sand_labels, cm,
            "Sr (ppm)", "Zr (ppm)",           "Sr vs Zr")
    scatter(axes[0, 2], MnO,     Sr_CaO, sand_labels, cm,
            "MnO (wt%)", "Sr / CaO",          "MnO vs Sr/CaO")
    scatter(axes[1, 0], Zr_SiO2, Ce_La,  sand_labels, cm,
            "Zr / SiO₂", "Ce / La",           "Zr/SiO₂ vs Ce/La")
    scatter(axes[1, 1], Al_Si,   Ti_Al,  sand_labels, cm,
            "Al₂O₃ / SiO₂", "TiO₂ / Al₂O₃", "Al₂O₃/SiO₂ vs TiO₂/Al₂O₃")
    ternary_scatter(axes[1, 2], MgFe, Ti_Al, Al_Si,
                    sand_labels, cm,
                    "(MgO/Fe₂O₃)×0.1", "TiO₂/Al₂O₃", "Al₂O₃/SiO₂",
                    "(MgO/Fe₂O₃)×0.1 – TiO₂/Al₂O₃ – Al₂O₃/SiO₂")

    plt.tight_layout(rect=[0, 0, 1, 0.97])
    return fig


# ── CLI ───────────────────────────────────────────────────────────────────────

def main():
    ap = argparse.ArgumentParser(
        description="Ancient Glass Geochemical Analysis Tool",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__)
    ap.add_argument("input", nargs="?", help="Input CSV or XLSX file")
    ap.add_argument("--save",    action="store_true",
                    help="Save figures as PNG instead of showing them")
    ap.add_argument("--out-dir", default=".", metavar="DIR",
                    help="Output directory for --save (default: current dir)")
    args = ap.parse_args()

    # Auto-detect input file
    if not args.input:
        import glob
        for pat in ("*.csv", "*.xlsx", "*.xls"):
            hits = sorted(glob.glob(pat))
            if hits:
                args.input = hits[0]
                print(f"[auto] Using {args.input}")
                break
    if not args.input:
        ap.print_help()
        sys.exit(1)

    print(f"Loading {args.input} …")
    data, n = load_data(args.input)
    samples = data.get("Sample", [f"S{i+1}" for i in range(n)])
    cols    = [k for k in data if k != "Sample"]
    print(f"  {n} samples,  {len(cols)} element columns")

    glass_labels = classify_glass(data, n)
    sand_labels  = classify_sand(data,  n)

    # ── Print classification table ─────────────────────────────────────────
    w = 24
    sep = "+" + "-"*14 + "+" + "-"*w + "+" + "-"*w + "+"
    print("\n" + sep)
    print(f"| {'Sample':<12} | {'Glass Provenance':<{w-2}} | {'Sand Provenance':<{w-2}} |")
    print(sep)
    for s, gl, sa in zip(samples, glass_labels, sand_labels):
        print(f"| {str(s):<12} | {gl:<{w-2}} | {sa:<{w-2}} |")
    print(sep)

    print("\nGlass provenance summary:")
    for lb in np.unique(glass_labels):
        print(f"  {lb:20s}: {(glass_labels == lb).sum():3d}")
    print("Sand provenance summary:")
    for lb in np.unique(sand_labels):
        print(f"  {lb:25s}: {(sand_labels == lb).sum():3d}")

    # ── Build plots ────────────────────────────────────────────────────────
    print("\nGenerating figures …")
    fig1 = build_flux_fig(data, n, glass_labels)
    fig2 = build_sand_fig(data, n, sand_labels)

    if args.save:
        os.makedirs(args.out_dir, exist_ok=True)
        base = os.path.splitext(os.path.basename(args.input))[0]
        p1 = os.path.join(args.out_dir, f"{base}_flux.png")
        p2 = os.path.join(args.out_dir, f"{base}_sand.png")
        pc = os.path.join(args.out_dir, f"{base}_classification.csv")
        fig1.savefig(p1, dpi=150, bbox_inches="tight")
        fig2.savefig(p2, dpi=150, bbox_inches="tight")
        with open(pc, "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["Sample", "Glass_Provenance", "Sand_Provenance"])
            for s, gl, sa in zip(samples, glass_labels, sand_labels):
                w.writerow([s, gl, sa])
        print(f"  Saved: {p1}")
        print(f"  Saved: {p2}")
        print(f"  Saved: {pc}")
    else:
        plt.show()


if __name__ == "__main__":
    main()
