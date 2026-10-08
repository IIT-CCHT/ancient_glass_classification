# Glass Provenance v1.1

### ovvero: *come ho smesso di preoccuparmi e ho imparato ad amare il giallo*

CCHT — IIT Venezia · ottobre 2026

---

## Per chi si era perso le puntate precedenti

*(gli altri possono controllare la mail per 30 secondi)*

- Carichiamo una tabella di composizioni (ossidi **wt%**, elementi **ppm**) e la trasciniamo nell'app
- L'app classifica ogni campione per:
  - **gruppo di vetro**: Roman Sb / Mn / Sb-Mn, Levantine I–II, Egypt I, HIMT, Foy…
  - **sabbia**, **fondente**, **coloranti / decoloranti**, **riciclo**
- Le regole sono intervalli min–max in `classification_rules.json`, e si modificano dalla GUI
- Caso studio: **Aquileia**, 280 analisi

---

## Come ci siamo arrivati

![timeline|1000](img/11_timeline.png)

Tutto quello che vedete in viola **esiste solo sul mio PC**. Niente panico, lo committo stasera.

---

## Il punto di partenza (v0.9)

![classification|900](img/01_classification.png)

Dieci tab, un sacco di scatter plot… e tutti piccoli piccoli.

---

# Parte 1 — v1.0

### *"Prof, non si vede niente"*

---

## Doppio clic su un grafico → si apre in una finestra sua

![sand|900](img/02_sand.png)

Tutti i grafici, in tutti i tab. La finestra è indipendente: se escludete campioni nel tab principale, lei non cambia.

---

## Zoom vero, finalmente

| prima (vista intera) | dopo (zoom sulla nuvola levantina) |
|---|---|
| ![](img/06_popout.png) | ![](img/07_popout_zoom.png) |

- **rotella**: zoom X+Y · **Ctrl**+rotella: solo X · **Shift**+rotella: solo Y
- **barre di range** sugli assi: trascini il centro per spostarti, gli estremi per zoomare
- clic sinistro/destro sui punti funziona ancora (seleziona / esclude)

---

## Effetto collaterale dello zoom

Guardate la vista intera di prima: c'è un campione con **CaO ≈ 200 wt%** e uno con **Al₂O₃ ≈ 130 wt%**.

Il vetro romano era avanzato, ma non *così* tanto.

> ⚠️ Da ricontrollare nel dataset: unità sbagliate? colonne scambiate?

---

# Parte 2 — v1.1

### *la tolleranza*

---

## Il problema: le regole sono sì/no

Campione **AG31_3**, regole Egypt I:

| | min | max | valore |
|---|---|---|---|
| Na₂O | 16 | 18 | **15.97** |
| MgO | 0.8 | 1.5 | **0.65** |
| CaO | 5.5 | 8.0 | **8.34** |

Mancano per un pelo, quindi la v0.9 dice: **Unknown**. 🤷

Il vetro romano non ha letto le nostre tabelle.

---

## La soluzione: una fascia gialla attorno a min e max

![band|1000](img/10_tolerance_band.png)

- **verde**: tutti i vincoli rispettati
- **giallo**: almeno un vincolo fuori, ma tutti entro la tolleranza
- **grigio**: nemmeno così

La tolleranza è **una sola, in %**, e vale per tutti i vincoli.

---

## Tab Results: ogni cella ha il suo colore

![results|950](img/05_results.png)

- prima si colorava tutta la riga, adesso ogni colonna (gruppo, flux, sabbia, riciclo…) ha il suo colore
- `Egypt I?` col punto di domanda vuol dire "quasi Egypt I"
- nell'export CSV restano le etichette pulite, senza `?`

---

## Doppio clic su una cella → vedete perché

![rules view|850](img/08_rules_view.png)

Ogni vincolo è colorato con il valore reale del campione. Se cambiate la tolleranza qui, i colori si aggiornano subito, senza *Save & Apply*.

---

## Dove si imposta

![rules edit|800](img/09_rules_edit.png)

```json
"__tolerance__": 50.0
```

Viene salvata nel JSON delle regole. Valore di default: 10%. Quello attuale: 50% (sì, l'ho messo io, ne parliamo tra due slide).

---

## Quanto pesa la tolleranza su Aquileia

![sensitivity|1000](img/12_tolerance_sensitivity.png)

- **Classification**: solo **12/280** match pieni, a qualunque tolleranza. I gialli salgono 0 → 47 → 95 → 128
- **Sabbia**: 207 verdi, quasi tutti gli altri diventano gialli già al 10%
- **Flux** e **Recycling**: già al 10% **tutti** i non-verdi diventano gialli 🤔

---

## Perché Flux e Recycling diventano tutti gialli

Il margine è una % **dell'ampiezza dell'intervallo**. Con i limiti "aperti" diventa enorme:

| regola | intervallo | margine al 10% |
|---|---|---|
| Plant ash, MgO | 1.5 – 100 wt% | **±9.85 wt%** |
| Natron, Na₂O | 10 – 100 wt% | **±9 wt%** |
| Secondary, Sb | 30 – 1 000 000 ppm | **±100 000 ppm** |

Quindi **la tolleranza ha senso solo per gli intervalli chiusi**.

---

## Qui serve il vostro parere

1. **12 match pieni su 280**: le regole sono troppo strette, o Aquileia è davvero un gran minestrone di vetro riciclato?
2. **Quale tolleranza?** 10%? 25%? Una per gruppo?
3. **Limiti aperti**: margine calcolato sul limite stesso (es. ±10% di 1.5) invece che sull'ampiezza? Oppure niente tolleranza su `max = 100`?
4. **Gli outlier** (CaO 200 wt%): chi ha l'Excel originale?

---

## Prossimi passi

- [ ] commit di v1.0 / v1.1 e del nuovo `classification_rules.json`
- [ ] build `.exe` v1.1 (oggi c'è ancora la 0.9 in `dist/`)
- [ ] sistemare il calcolo della tolleranza sui limiti aperti
- [ ] pulire gli outlier del dataset
- [ ] aggiornare il README (dice ancora "ultima: 0.9")

---

# Grazie!

### Domande, insulti, regole migliori?

*Gli screenshot sono dell'app vera, su `Aquileia_finale.xlsx` — nessun vetro è stato maltrattato.*
