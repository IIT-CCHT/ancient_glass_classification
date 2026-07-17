---

## Italiano

Glass Provenance è un'applicazione desktop per la classificazione geochimica e l'analisi di provenienza di vetri antichi (romani), con il corpus di Aquileia come caso di studio.

> Uno studio separato e indipendente sul **rilevamento del crizzling** (rilevamento e quantificazione tramite AI di reticoli di micro-fratture nei vetri storici) si trova nella sottocartella [`Glass Provenance/crizzling/`](Glass%20Provenance/crizzling/).

### Struttura del repository

Glass Provenance/glassprov0.1.py … glassprov0.9.py: Codice sorgente dell'app, nelle sue versioni successive (ultima: `glassprov0.9.py`) 
Glass Provenance/classification_rules.json - Vincoli composizionali usati per classificare ogni campione, modificabili dall'editor *Rules* integrato nell'app 
Glass Provenance/Aquileia*.xlsx, Aquileia*.csv - Dataset di Aquileia e file di lavoro correlati (dati grezzi, fattori di conversione, backup)
Glass Provenance/info/ - Informazioni di supporto sui campioni
Glass Provenance/output/ - Risultati di classificazione e grafici esportati
Glass Provenance/dist/glassprov0.9/ - Build Windows pronta all'uso (PyInstaller) 
Glass Provenance/*.spec - Spec di build PyInstaller
Glass Provenance/crizzling/ - Studio separato sul rilevamento del crizzling (vedi nota sopra) — non trattato da questo README |

### L'applicazione

Una GUI Tkinter che carica una tabella CSV/XLSX di composizioni chimiche (ossidi in wt% e/o elementi in ppm) e classifica automaticamente ogni campione per:

- Gruppo di vetro base (Roman Sb / Roman Mn / Roman Sb-Mn, Levantine I–II, Egypt I, HIMT/HIMTa/HIMTb, HLIMT, Foy 1–2…)
- Provenienza della sabbia (Egitto, costa levantina, costa siro-palestinese…)
- Tipo di fondente (natron, cenere di piante, alcali misti)
- Coloranti, decoloranti e opacizzanti, indicatori di riciclo

Schede di analisi: Raw Data, Classification, Flux, Sand Provenance, Decolourants & Opacifiers, Colourants, Recycling, Rare Earth Elements (normalizzati UCC), Multivariate Statistics (PCA), Results.

Funzionalità principali:

- Drag & drop di file CSV/XLSX (con conversione automatica ossido↔elemento tramite fattori stechiometrici)
- Grafici interattivi: clic sinistro su un punto per selezionare il campione, clic destro per escluderlo/riattivarlo (i grafici si aggiornano in tempo reale)
- Regole di classificazione modificabili: i vincoli composizionali di ogni gruppo risiedono in `classification_rules.json` e sono modificabili dall'editor Rules integrato
- Esportazione dei risultati di classificazione in CSV

### Esecuzione da sorgente


pip install matplotlib numpy tkinterdnd2
python "Glass Provenance/glassprov0.9.py"


### Eseguibile Windows

È disponibile un binario precompilato in `Glass Provenance/dist/glassprov0.9/glassprov0.9.exe` (creato con PyInstaller — vedere i file `.spec` per ricompilarlo).


---

## English

Research repository of the **Center for Cultural Heritage Technology (CCHT) — Istituto Italiano di Tecnologia (IIT)**, Venice. **Glass Provenance** is a desktop application for the geochemical classification and provenance analysis of ancient (Roman) glass, with the Aquileia assemblage as case study.

> A separate, unrelated study on **crizzling detection** (AI-based detection and quantification of micro-crack networks in historical glass) lives in the [`Glass Provenance/crizzling/`](Glass%20Provenance/crizzling/) subfolder.

### Repository layout

| Path | Content |
|---|---|
| `Glass Provenance/glassprov0.1.py` … `glassprov0.9.py` | Source code of the app, in successive versions (latest: `glassprov0.9.py`) |
| `Glass Provenance/classification_rules.json` | Compositional constraints used to classify each sample, editable from the app's *Rules* editor |
| `Glass Provenance/Aquileia*.xlsx`, `Aquileia*.csv` | Aquileia dataset and related working files (raw data, conversion factors, backups) |
| `Glass Provenance/info/` | Supporting sample information |
| `Glass Provenance/output/` | Exported classification results and plots |
| `Glass Provenance/dist/glassprov0.9/` | Ready-to-run Windows build (PyInstaller) |
| `Glass Provenance/*.spec` | PyInstaller build specs |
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
- **Editable classification rules**: the compositional constraints of every group live in `classification_rules.json` and can be modified from the built-in *Rules* editor
- Export of the classification results to CSV

### Running from source

```bash
pip install matplotlib numpy tkinterdnd2
python "Glass Provenance/glassprov0.9.py"
```

### Windows executable

A pre-built binary is available at `Glass Provenance/dist/glassprov0.9/glassprov0.9.exe` (built with PyInstaller — see the `.spec` files to rebuild).

