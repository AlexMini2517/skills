# /// script
# requires-python = ">=3.10"
# dependencies = [
#     "pymupdf>=1.23.0",
# ]
# ///
"""
inspect_layout.py - Surgical PDF Layout & Drawing Inspector

Inspects precise text baselines, bboxes, fonts, line height (delta y),
and detects nearby vector paths (table lines, borders) to prevent
accidental corruption during redaction.

Usage:
    uv run inspect_layout.py <pdf_path> [--page 0] [--filter "search text"] [--danger-distance 2.0] [--json]
"""

import sys
import json
import argparse
from pathlib import Path
import pymupdf as fitz


def inspect_page(pdf_path: str, page_num: int = 0, filter_text: str | None = None, danger_dist: float = 2.0, as_json: bool = False):
    path = Path(pdf_path)
    if not path.is_file():
        print(f"Error: PDF file '{pdf_path}' not found.", file=sys.stderr)
        sys.exit(1)

    doc = fitz.open(str(path))
    if page_num < 0 or page_num >= len(doc):
        print(f"Error: Page {page_num} out of bounds (total pages: {len(doc)}).", file=sys.stderr)
        sys.exit(1)

    page = doc[page_num]
    rect = page.rect
    page_dict = page.get_text("dict")
    drawings = page.get_drawings()

    # Pre-process drawings for fast proximity checks
    vector_rects = []
    for d in drawings:
        r = d.get("rect")
        if r:
            vector_rects.append(fitz.Rect(r))

    output_data = {
        "file": str(path.resolve()),
        "page": page_num,
        "width": rect.width,
        "height": rect.height,
        "total_drawings": len(drawings),
        "blocks": []
    }

    raw_blocks = page_dict.get("blocks", [])
    for b_idx, b in enumerate(raw_blocks):
        if b.get("type") != 0:  # 0 is text block
            continue

        b_bbox = b.get("bbox")
        lines = b.get("lines", [])
        block_entry = {
            "block_index": b_idx,
            "bbox": [round(c, 2) for c in b_bbox],
            "lines": []
        }

        prev_y = None
        for l_idx, line in enumerate(lines):
            l_bbox = line.get("bbox")
            spans = line.get("spans", [])
            if not spans:
                continue

            # First span origin establishes line baseline
            first_span = spans[0]
            origin_x, origin_y = first_span.get("origin", (l_bbox[0], l_bbox[3]))
            delta_y = round(origin_y - prev_y, 2) if prev_y is not None else None
            prev_y = origin_y

            line_text = "".join(s.get("text", "") for s in spans)

            # Apply text filter if provided
            if filter_text and filter_text.lower() not in line_text.lower():
                continue

            # Check vector danger
            line_rect = fitz.Rect(l_bbox)
            danger_warnings = []
            for vr in vector_rects:
                # Check horizontal danger (near left or right edge of line)
                near_left = abs(line_rect.x0 - vr.x1) <= danger_dist or abs(line_rect.x0 - vr.x0) <= danger_dist
                near_right = abs(line_rect.x1 - vr.x0) <= danger_dist or abs(line_rect.x1 - vr.x1) <= danger_dist
                # Check vertical danger (near top or bottom edge of line)
                near_top = abs(line_rect.y0 - vr.y1) <= danger_dist or abs(line_rect.y0 - vr.y0) <= danger_dist
                near_bottom = abs(line_rect.y1 - vr.y0) <= danger_dist or abs(line_rect.y1 - vr.y1) <= danger_dist

                # Vertical border danger (line x inside or extremely close)
                if (near_left or near_right) and (vr.y0 <= line_rect.y1 and vr.y1 >= line_rect.y0):
                    danger_warnings.append({
                        "type": "vertical_border",
                        "vector_rect": [round(c, 2) for c in vr],
                        "dist_x0": round(line_rect.x0 - vr.x1, 2)
                    })
                elif (near_top or near_bottom) and (vr.x0 <= line_rect.x1 and vr.x1 >= line_rect.x0):
                    danger_warnings.append({
                        "type": "horizontal_border",
                        "vector_rect": [round(c, 2) for c in vr]
                    })

            span_entries = []
            for s in spans:
                flags = s.get("flags", 0)
                is_bold = bool(flags & 16) or ("bold" in s.get("font", "").lower())
                is_italic = bool(flags & 2) or ("italic" in s.get("font", "").lower() or "oblique" in s.get("font", "").lower())
                span_entries.append({
                    "text": s.get("text", ""),
                    "font": s.get("font", ""),
                    "size": round(s.get("size", 0), 2),
                    "origin": [round(c, 2) for c in s.get("origin", (0, 0))],
                    "bbox": [round(c, 2) for c in s.get("bbox", (0, 0, 0, 0))],
                    "bold": is_bold,
                    "italic": is_italic,
                    "color": s.get("color", 0)
                })

            block_entry["lines"].append({
                "line_index": l_idx,
                "text": line_text,
                "origin": [round(origin_x, 2), round(origin_y, 2)],
                "bbox": [round(c, 2) for c in l_bbox],
                "delta_y": delta_y,
                "spans": span_entries,
                "vector_danger": danger_warnings
            })

        if block_entry["lines"]:
            output_data["blocks"].append(block_entry)

    if as_json:
        print(json.dumps(output_data, indent=2, ensure_ascii=False))
        return

    # Formatted terminal print
    print("=" * 80)
    print(f"SURGICAL PDF INSPECTION: {path.name} (Page {page_num + 1}/{len(doc)})")
    print(f"Dimensions: {rect.width:.2f} x {rect.height:.2f} pt | Total Vector Drawings: {len(drawings)}")
    print("=" * 80)

    if not output_data["blocks"]:
        print("No matching text blocks found.")
        return

    for b in output_data["blocks"]:
        print(f"\n[BLOCK {b['block_index']}] BBox: {b['bbox']}")
        print("-" * 80)
        for l in b["lines"]:
            delta_str = f"Δy={l['delta_y']:>5.2f} pt" if l['delta_y'] is not None else "Δy=first"
            primary_font = l["spans"][0]["font"] if l["spans"] else "Unknown"
            primary_size = l["spans"][0]["size"] if l["spans"] else 0
            is_bold = l["spans"][0]["bold"] if l["spans"] else False
            weight_str = "BOLD" if is_bold else "REG "

            print(f"  Line {l['line_index']:<2} | Base: ({l['origin'][0]:>6.2f}, {l['origin'][1]:>6.2f}) | {delta_str} | {weight_str} {primary_size:>4.1f}pt ({primary_font})")
            print(f"    Text: \"{l['text']}\"")

            if l["vector_danger"]:
                for danger in l["vector_danger"]:
                    print(f"    ⚠️  [VECTOR DANGER] Adjacent {danger['type']} at {danger['vector_rect']}!")
                    if "dist_x0" in danger:
                        print(f"        -> Redaction x0 must be >= {danger['vector_rect'][2] + 0.5:.2f} pt to avoid cutting this border.")


def main():
    parser = argparse.ArgumentParser(description="Surgically inspect PDF text coordinates, fonts, baselines, and vector drawings.")
    parser.add_argument("pdf_path", help="Path to PDF file")
    parser.add_argument("-p", "--page", type=int, default=0, help="Page number (0-indexed, default: 0)")
    parser.add_argument("-f", "--filter", type=str, default=None, help="Filter text query")
    parser.add_argument("-d", "--danger-distance", type=float, default=2.0, help="Threshold in pt to warn about vector borders (default: 2.0 pt)")
    parser.add_argument("--json", action="store_true", help="Output as JSON")

    args = parser.parse_args()
    inspect_page(args.pdf_path, args.page, args.filter, args.danger_distance, args.json)


if __name__ == "__main__":
    main()
