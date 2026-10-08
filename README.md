---

## Italiano

Glass Provenance è un'applicazione desktop per la classificazione geochimica e l'analisi di provenienza di vetri antichi (romani), con il corpus di Aquileia come caso di studio.

> Uno studio separato e indipendente sul **rilevamento del crizzling** (rilevamento e quantificazione tramite AI di reticoli di micro-fratture nei vetri storici) si trova nella sottocartella [`Glass Provenance/crizzling/`](Glass%20Provenance/crizzling/).

### Struttura del repository

| Percorso | Contenuto |
|---|---|
| `Glass Provenance/glassprov0.1.py` … `glassprov1.1.py` | Codice sorgente dell'app, nelle sue versioni successive (ultima: `glassprov1.1.py`) |
| `Glass Provenance/classification_rules.json` | Vincoli composizionali usati per classificare ogni campione e tolleranza generale (`__tolerance__`), modificabili dall'editor *Rules* integrato |
| `Glass Provenance/Aquileia*.xlsx`, `Aquileia*.csv` | Dataset di Aquileia e file di lavoro correlati (dati grezzi, fattori di conversione, backup) |
| `Glass Provenance/slides/` | Slide Obsidian di presentazione della v1.1 (con screenshot e infografiche in `img/`) |
| `Glass Provenance/info/` | Informazioni di supporto sui campioni |
| `Glass Provenance/output/` | Risultati di classificazione e grafici esportati |
| `Glass Provenance/crizzling/` | Studio separato sul rilevamento del crizzling (vedi nota sopra) — non trattato da questo README |

### L'applicazione

Una GUI Tkinter che carica una tabella CSV/XLSX di composizioni chimiche (ossidi in wt% e/o elementi in ppm) e classifica automaticamente ogni campione per:

- **Gruppo di vetro base** (Roman Sb / Roman Mn / Roman Sb-Mn, Levantine I–II, Egypt I, HIMT/HIMTa/HIMTb, HLIMT, Foy 1–2…)
- **Provenienza della sabbia** (Egitto, costa levantina, costa siro-palestinese…)
- **Tipo di fondente** (natron, cenere di piante, alcali misti)
- Coloranti, decoloranti e opacizzanti, indicatori di riciclo

Schede di analisi: Raw Data, Classification, Flux, Sand Provenance, Decolourants & Opacifiers, Colourants, Recycling, Rare Earth Elements (normalizzati UCC), Multivariate Statistics (PCA), Results.

Funzionalità principali:

- **Drag & drop** di file CSV/XLSX (con conversione automatica ossido↔elemento tramite fattori stechiometrici)
- Grafici interattivi: clic sinistro su un punto per selezionare il campione, clic destro per escluderlo/riattivarlo (i grafici si aggiornano in tempo reale)
- **Grafici a finestra** (v1.0): doppio clic su un grafico per aprirlo in una finestra indipendente e ridimensionabile, con zoom a rotella (Ctrl = solo X, Shift = solo Y) e barre di range trascinabili sugli assi
- **Regole di classificazione modificabili**: i vincoli composizionali di ogni gruppo risiedono in `classification_rules.json` e sono modificabili dall'editor Rules integrato
- **Tolleranza** (v1.1): una percentuale unica, impostata nella finestra Rules, crea una fascia "quasi" attorno a min/max di ogni vincolo (margine = |max − min| × tolleranza). Nella scheda Results ogni cella è colorata singolarmente: verde = match, giallo = quasi (es. `Egypt I?`), grigio = nessun match. Doppio clic su una cella mostra il dettaglio vincolo per vincolo
- Esportazione dei risultati di classificazione in CSV
- Gli errori imprevisti vengono mostrati in una finestra e registrati in `glassprov_error.log` accanto all'app

> ⚠️ Con limiti "aperti" (es. `MgO 1.5–100`, `Sb 30–1 000 000`) il margine della tolleranza diventa molto ampio: già al 10% quasi tutti i campioni risultano "quasi" per quel gruppo.

### Esecuzione da sorgente

```bash
pip install matplotlib numpy pandas openpyxl tkinterdnd2
python "Glass Provenance/glassprov1.1.py"
```

### Eseguibile Windows

L'eseguibile si crea con PyInstaller (la cartella `dist/` non è versionata; `glassprov1.1.spec` sì):

```bash
cd "Glass Provenance"
python -m PyInstaller --noconfirm glassprov1.1.spec
```

Il risultato è `Glass Provenance/dist/glassprov1.1/glassprov1.1.exe`. Copiare `classification_rules.json` nella stessa cartella dell'exe: l'app lo legge (e lo salva) da lì. Lo spec esclude i pacchetti pesanti non usati (torch, tensorflow, scipy…) che PyInstaller altrimenti includerebbe dall'ambiente Python globale: la build passa da ~7 GB a ~130 MB.

---

## English

Research repository of the **Center for Cultural Heritage Technology (CCHT) — Istituto Italiano di Tecnologia (IIT)**, Venice. **Glass Provenance** is a desktop application for the geochemical classification and provenance analysis of ancient (Roman) glass, with the Aquileia assemblage as case study.

> A separate, unrelated study on **crizzling detection** (AI-based detection and quantification of micro-crack networks in historical glass) lives in the [`Glass Provenance/crizzling/`](Glass%20Provenance/crizzling/) subfolder.

### Repository layout

| Path | Content |
|---|---|
| `Glass Provenance/glassprov0.1.py` … `glassprov1.1.py` | Source code of the app, in successive versions (latest: `glassprov1.1.py`) |
| `Glass Provenance/classification_rules.json` | Compositional constraints used to classify each sample and the general tolerance (`__tolerance__`), editable from the app's *Rules* editor |
| `Glass Provenance/Aquileia*.xlsx`, `Aquileia*.csv` | Aquileia dataset and related working files (raw data, conversion factors, backups) |
| `Glass Provenance/slides/` | Obsidian slide deck presenting v1.1 (screenshots and infographics in `img/`) |
| `Glass Provenance/info/` | Supporting sample information |
| `Glass Provenance/output/` | Exported classification results and plots |
| `Glass Provenance/crizzling/` | Separate crizzling-detection study (see note above) — not covered by this README |

### The application

A Tkinter GUI that loads a CSV/XLSX table of chemical compositions (oxides wt% and/or elements in ppm) and automatically classifies each sample by:

- **Base glass group** (Roman Sb / Roman Mn / Roman Sb-Mn, Levantine I–II, Egypt I, HIMT/HIMTa/HIMTb, HLIMT, Foy 1–2…)
- **Sand provenance** (Egypt, Levantine, Syro-Palestinian coast…)
- **Flux type** (natron, plant ash, mixed alkali)
- Colourants, decolourants and opacifiers, recycling indicators

Analysis tabs: Raw Data, Classification, Flux, Sand Provenance, Decolourants & Opacifiers, Colourants, Recycling, Rare Earth Elements (UCC-normalised), Multivariate Statistics (PCA), Results.

Key features:

- **Drag & drop** of CSV/XLSX files (with automatic oxide↔element conversion via stoichiometric factors)
- Interactive plots: left-click a point to select the sample, right-click to exclude/reactivate it (plots are redrawn live)
- **Pop-out plots** (v1.0): double-click any plot to open it in its own resizable window, with wheel zoom (Ctrl = X only, Shift = Y only) and draggable range bars on the axes
- **Editable classification rules**: the compositional constraints of every group live in `classification_rules.json` and can be modified from the built-in *Rules* editor
- **Tolerance** (v1.1): a single percentage, set in the Rules window, adds a "near miss" band around each constraint's min/max (margin = |max − min| × tolerance). In the Results tab every cell is coloured on its own: green = match, yellow = near miss (e.g. `Egypt I?`), grey = no match. Double-click a cell for the per-constraint breakdown
- Export of the classification results to CSV
- Unexpected errors are shown in a dialog and logged to `glassprov_error.log` next to the app

> ⚠️ With open-ended limits (e.g. `MgO 1.5–100`, `Sb 30–1,000,000`) the tolerance margin becomes very wide: already at 10% almost every sample becomes a near miss for that group.

### Running from source

```bash
pip install matplotlib numpy pandas openpyxl tkinterdnd2
python "Glass Provenance/glassprov1.1.py"
```

### Windows executable

Build it with PyInstaller (the `dist/` folder is not version-controlled; `glassprov1.1.spec` is):

```bash
cd "Glass Provenance"
python -m PyInstaller --noconfirm glassprov1.1.spec
```

The output is `Glass Provenance/dist/glassprov1.1/glassprov1.1.exe`. Copy `classification_rules.json` next to the exe: the app reads (and saves) it from there. The spec excludes heavy unused packages (torch, tensorflow, scipy…) that PyInstaller would otherwise pull in from the global Python environment, bringing the build from ~7 GB down to ~130 MB.
