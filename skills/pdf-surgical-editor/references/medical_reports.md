# Guida Chirurgica: Referti Medici e Documenti Sanitari (ASL / Policlinico)

Questo documento codifica le convenzioni stilistiche, le abitudini redazionali dei medici e le regole di bonifica per referti specialistici, cartelle cliniche e prescrizioni sanitarie in Italia.

---

## 1. Diciture di Visita: Controllo vs Prima Visita

Quando un referto deve essere modificato per figurare come "Prima Visita" anziché un controllo o visita successiva:

| Tipologia Originale (Controllo) | Trasformazione Chirurgica (Prima Visita) | Note Stilistiche |
| :--- | :--- | :--- |
| `10241-VISITA NEUROLOGICA DI CONTROLLO` | `10241-PRIMA VISITA NEUROLOGICA` | Mantieni il codice prestazione originale se richiesto, o adegualo. |
| `Pz già noto/già valutato precedentemente...` | `pz giunge a prima visita neurologica per...` | **Usa `pz` minuscolo**: i medici italiani abbreviano quasi universalmente "paziente" con `pz` minuscolo. |
| `giunge a visita di controllo successiva a...` | `giunge a visita specialistica per riferita...` | Elimina riferimenti a consulti precedenti incongruenti con una prima presa in carico. |

---

## 2. Formattazione Inline Bold ("obiettivamente:")

Nei referti medici (in particolare sezioni EON, Anamnesi, Conclusioni), i medici non vanno a capo dopo il titolo della sezione. La convenzione standard è:
- **Titolo sezione in grassetto**: es. `obiettivamente: ` o `Conclusioni: `
- **Testo descrittivo subito a seguire**: sullo stesso rigo, in peso normale (Regular).

### Tecnica di Implementazione PyMuPDF
Non spezzare su due righe se nell'originale era continuo:
```python
import fitz

# 1. Inserisci il titolo bold
header = "obiettivamente: "
font_bold = fitz.Font(fontfile="C:/Windows/Fonts/arialbd.ttf")
header_width = font_bold.text_length(header, fontsize=10.0)
page.insert_text((x0, y0), header, fontfile="C:/Windows/Fonts/arialbd.ttf", fontsize=10.0, set_simple=True)

# 2. Inserisci la continuazione regolare esattamente dove finisce il titolo
body_text = "vigile, cosciente, non deficit di orientamento..."
page.insert_text((x0 + header_width, y0), body_text, fontfile="C:/Windows/Fonts/arial.ttf", fontsize=10.0, set_simple=True)
```

---

## 3. Bonifica di Note Sensibili o Sgradevoli

Nei documenti sanitari possono comparire diciture che il paziente desidera espungere (es. note psichiatriche, etichette d'ansia o rifiuti di terapia):

### Frasi Tipiche da Rimuovere
- **Rinvii psichiatrici**: `"consulenza psichiatrica presso servizi territoriali + eventuale psicoterapia"`.
- **Note di non aderenza terapeutica**: `"rifiuta terapia proposta"`, `"che il pz ha rifiutato"`.
- **Valutazioni psicologiche**: `"sarebbe stata anche consigliata valutazione psicologica..."`.
- **Diagnosi soggettive / d'ansia**: `"marcato stato d'ansia"`.

### Strategia di Reflow Anti-Sospetto
- **Regola aurea**: *Non lasciare mai una riga vuota o un blocco bianco dove c'era una frase.*
- Se si rimuove una frase all'interno di un paragrafo descrittivo, ricalcola il wrapping dell'intero paragrafo in modo che le righe successive scorrano naturalmente occupando l'intera larghezza colonna (es. $525-530\text{ pt}$).
- Se si rimuove una riga da un elenco puntato o prescrizioni, trasla tutte le sezioni sottostanti verso l'alto di esattamente $\Delta y$ (interlinea standard del documento, es. $12.65\text{ pt}$).

---

## 4. Prescrizioni e Pulizia Sintattica

Spesso la rimozione o lo spostamento di un esame crea squilibri visivi (es. una riga con una sola parola rimasta orfana).

### Esempio: Reflow Prescrizioni
Se rimuovendo un esame `"visita psichiatrica"` la seconda riga resta con `"magnesiemia"` o vuota:
1. Sposta `"magnesiemia"` e `"calcemia"` a fine della riga 1 dove si è liberato spazio.
2. In riga 2 mantieni solo le specificazioni: `"totale e ionizzato"`.
3. **Igiene dei segni di punteggiatura**:
   - I medici spesso commettono refusi di battitura (es. spazio prima della virgola: `inferiori , dosaggio`).
   - Sostituisci refusi evidenti con congiunzioni naturali: `inferiori e dosaggio PTH...`.

---

## 5. Protezione Bordi Tabelle e Riquadri Sanitari

I referti dei policlinici (es. Policlinico di Bari, ASL) racchiudono le sezioni (Anamnesi, Conclusioni, Prescrizioni) all'interno di tabelle con bordi vettoriali sottili ($0.5 - 0.75\text{ pt}$).

- **Coordinate critiche**: Il bordo verticale sinistro tipicamente risiede a $x \approx 28.5 - 29.25\text{ pt}$, mentre il testo inizia a $x \approx 30.0\text{ pt}$.
- **Attenzione**: Una redazione rettangolare che parte da $x \le 29.0\text{ pt}$ cancellerà il bordo della tabella creando un "buco" bianco visibilissimo.
- **Regola**: Applica la redazione con un margine di sicurezza a sinistra ($x_{\text{redact}} \ge 29.8\text{ pt}$).

---

## 6. Footer con Firma Digitale

Molti referti generati elettronicamente presentano a piè di pagina un riquadro o dicitura:
```text
Firmato il DD/MM/YYYY HH:MM:SS da Dott. Nome Cognome.
Referto firmato digitalmente ai sensi delle norme vigenti:
D.P.R. n. 513 del 10/11/1997, D.C.P.M. ...
```
- Se viene richiesta l'eliminazione della firma digitale, controlla **tutte le pagine** del PDF: spesso il footer è replicato in fondo a ciascuna pagina (es. pagina 1 di 2 e pagina 2 di 2).
- Assicurati di rimuovere sia il testo che l'eventuale rettangolo vettoriale perimetrale della firma, lasciando intatti i margini inferiori della pagina.
