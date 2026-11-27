---
name: pdf-surgical-editor
description: Surgically edit, remove, replace, or reflow text in existing compiled PDF documents (especially medical records, official reports, certificates, contracts, and administrative forms) without leaving blank spaces, visible redactions, misaligned paragraphs, or broken table lines. Triggers on "modifica questo pdf", "rimuovi testo da pdf", "edit pdf", "togli questa frase dal pdf", "sposta questa parola", "senza lasciare spazi vuoti/buchi", "sistema interlinea pdf", "modifica referto", "preserva bordi tabella pdf", or any surgical PDF layout manipulation.
---

# PDF Surgical Editor

Manipulate pre-compiled PDF documents with surgical precision. Unlike naive PDF editors that leave suspicious blank gaps, blur borders, or misalign baselines, this skill applies exact metric matching, vector protection, font normalization, and paragraph reflow so the resulting document is visually indistinguishable from an original export.

---

## When to Use This Skill

- Removing unwanted words, phrases, or entire paragraphs without leaving an empty hole.
- Reflowing wrapped paragraphs upward or redistributing lines across a fixed column width.
- Preserving adjacent vector table borders, underlines, or frames.
- Replacing text while matching exact font metrics, weights (bold/regular), and baseline coordinates.
- Sanitizing medical reports (referti ASL, policlinico), official certificates, or legal notices.
- Stripping digital signature footer stamps across multi-page documents.

---

## Bundled Resources & Quick Links

- [inspect_layout.py](file:///d:/Users/Alex/Documents/MEGA/2-learning/coding/markdown/skills/skills/pdf-surgical-editor/scripts/inspect_layout.py): CLI tool to map exact baselines, bboxes, fonts, line spacing ($\Delta y$), and detect nearby vector borders.
- [verify_crop.py](file:///d:/Users/Alex/Documents/MEGA/2-learning/coding/markdown/skills/skills/pdf-surgical-editor/scripts/verify_crop.py): CLI tool to generate 300 DPI comparative crops and execute text assertions.
- [references/medical_reports.md](file:///d:/Users/Alex/Documents/MEGA/2-learning/coding/markdown/skills/skills/pdf-surgical-editor/references/medical_reports.md): Guide for Italian medical report conventions, incipits, inline bold styles, and sensitive text cleanup.

> [!IMPORTANT]
> Python on this machine is managed exclusively with `uv`. Always run helper scripts and custom edit scripts using `uv run`.

---

## The 4-Phase Surgical Workflow

```mermaid
flowchart TD
    Phase1["Phase 1: Inspection & Coordinate Mapping\n(inspect_layout.py)"] --> Phase2["Phase 2: Vector Drawing Safety Check\n(Detect table borders within < 1 pt)"]
    Phase2 --> Phase3["Phase 3: Surgical Redaction & Reflow\n(PyMuPDF with TrueType fonts & set_simple=True)"]
    Phase3 --> Phase4["Phase 4: Verification & High-Res Crop\n(verify_crop.py at 300 DPI + text assertions)"]
```

### Phase 1: Structural & Layout Inspection

Never guess coordinates. Run the layout inspector first:

```bash
uv run "d:/Users/Alex/Documents/MEGA/2-learning/coding/markdown/skills/skills/pdf-surgical-editor/scripts/inspect_layout.py" "<pdf_path>" --page 0
```

To focus on a specific phrase or section:
```bash
uv run "d:/Users/Alex/Documents/MEGA/2-learning/coding/markdown/skills/skills/pdf-surgical-editor/scripts/inspect_layout.py" "<pdf_path>" --page 0 --filter "Prescrizioni"
```

#### What to record from the inspection:
1. **Line baseline coordinates $(x, y)$**: PyMuPDF's `origin` field in span dict.
2. **Line height delta ($\Delta y$)**: Difference between consecutive line baselines ($y_{i+1} - y_i$). Standard $10\text{ pt}$ text usually has $\Delta y \approx 12.5 - 13.0\text{ pt}$.
3. **Column bounds**: Left margin $x_0$, right margin $x_1$, and available width $W = x_1 - x_0$.
4. **Font characteristics**: Base font (Arial, Helvetica, Times), size in pt, and flags (bold/italic).

---

### Phase 2: Vector & Drawing Protection

Tables, boxes, and underlines in PDFs are vector paths rendered on the page canvas.
- A naive `add_redact_annot(rect)` that overlaps a vector border by even $0.2\text{ pt}$ will **erase** that border segment, leaving an obvious gap.
- `inspect_layout.py` automatically flags `[VECTOR DANGER]` when text is close to a drawing.
- **Rule**: If a vertical table line is at $x \in [28.5, 29.25]\text{ pt}$ and text starts at $x=30.0\text{ pt}$, start redaction at $x_0 \ge 29.8\text{ pt}$, NEVER at $x_0 \le 29.25\text{ pt}$.

---

### Phase 3: Surgical Redaction & Reflow

Implement the editing script using PyMuPDF (`fitz`).

#### 1. Font Selection: The CID/Type0 Trap
> [!CAUTION]
> **Do NOT use extracted subset fonts directly** (`doc.extract_font()`) for inserting new text. SubsetFonts in PDFs usually lack Unicode mappings for unreferenced characters and will render as empty boxes (`□□□`).
> Always use standard system TrueType fonts (e.g. `C:/Windows/Fonts/arial.ttf`, `arialbd.ttf`) with `set_simple=True`.

#### 2. Avoiding Non-Breaking Space Artifacts
When calling `page.insert_text()`, always specify `set_simple=True`. Without this flag, PyMuPDF can encode spaces as `\xa0` (non-breaking spaces), causing text extractors or search tools to fail text assertions.

#### 3. Core PyMuPDF Implementation Template

```python
# /// script
# requires-python = ">=3.10"
# dependencies = ["pymupdf>=1.23.0"]
# ///
import fitz

doc = fitz.open("original.pdf")
page = doc[0]

# 1. Redact target area cleanly (white fill)
redact_rect = fitz.Rect(29.8, 100.0, 560.0, 150.0)
page.add_redact_annot(redact_rect, fill=(1, 1, 1))
page.apply_redactions()

# 2. Prepare system fonts
font_reg = "C:/Windows/Fonts/arial.ttf"
font_bold = "C:/Windows/Fonts/arialbd.ttf"
font_size = 10.0

# 3. Reflow text lines with mathematical precision
lines = [
    "Prima riga riscritta e riallineata al margine sinistro.",
    "Seconda riga che continua fluidamente senza lasciare spazi vuoti.",
]
start_x = 30.0
start_y = 108.5  # Exact baseline matching original
delta_y = 12.65  # Measured line height

for i, line in enumerate(lines):
    page.insert_text(
        (start_x, start_y + i * delta_y),
        line,
        fontfile=font_reg,
        fontsize=font_size,
        set_simple=True
    )

doc.save("modified_clean.pdf")
```

#### 4. Inline Multi-Span Formatting (e.g., Bold Label + Regular Text)
When a line starts with a bold section title (e.g. `obiettivamente:`) followed by regular text:
```python
label = "obiettivamente: "
label_font = fitz.Font(fontfile="C:/Windows/Fonts/arialbd.ttf")
label_width = label_font.text_length(label, fontsize=10.0)

# Insert bold label
page.insert_text((start_x, y), label, fontfile="C:/Windows/Fonts/arialbd.ttf", fontsize=10.0, set_simple=True)
# Insert regular body on the exact same line
page.insert_text((start_x + label_width, y), "vigile, orientato...", fontfile="C:/Windows/Fonts/arial.ttf", fontsize=10.0, set_simple=True)
```

---

### Phase 4: High-Res Crop Comparison & Assertion Testing

Never conclude an edit without automated visual and text verification:

```bash
uv run "d:/Users/Alex/Documents/MEGA/2-learning/coding/markdown/skills/skills/pdf-surgical-editor/scripts/verify_crop.py" \
  "original.pdf" "modified_clean.pdf" \
  --page 0 \
  --bbox "25.0,90.0,565.0,160.0" \
  --output "crop_verification.png" \
  --assert-absent "deleted phrase" \
  --assert-present "preserved text"
```

- **Visual check**: Generates a side-by-side 300 DPI rendering of before vs after to verify alignment, font weight match, and intact table lines.
- **Assertion check**: Guarantees deleted phrases are completely eradicated and preserved lines remain searchable in the PDF stream.

---

## Common Pitfalls & Checklist

| Problem | Root Cause | Surgical Solution |
| :--- | :--- | :--- |
| **Square boxes (`□□□`)** | Embedded subset font has no ToUnicode map | Use system font (`C:/Windows/Fonts/arial.ttf`) with `set_simple=True`. |
| **Missing table border** | Redaction rectangle overlapping vector line | Check `inspect_layout.py`; start redaction $\ge 0.5\text{ pt}$ away from vector path. |
| **Text assertion fails** | PyMuPDF mapped spaces to `\xa0` (NBSP) | Ensure `set_simple=True` is passed to `insert_text()`. |
| **Uneven paragraph flow** | Naive line-by-line edit leaving short lines | Concatenate paragraph text, recalculate line wraps at $\approx 525\text{ pt}$ width, and reflow all lines. |
| **Noticeable jump between sections** | Arbitrary line spacing | Measure original baseline distance ($\Delta y$) and paragraph break ($2 \times \Delta y$). |
| **Digital signatures leftover** | Stamp present on multiple pages | Inspect and apply redactions across all pages of the document. |
