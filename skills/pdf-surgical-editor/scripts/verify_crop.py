# /// script
# requires-python = ">=3.10"
# dependencies = [
#     "pymupdf>=1.23.0",
#     "pillow>=10.0.0",
# ]
# ///
"""
verify_crop.py - Surgical PDF Verification & High-Res Crop Comparator

Renders 300 DPI comparative crops before/after editing and validates
text assertions (absent phrases, preserved phrases).

Usage:
    uv run verify_crop.py <orig_pdf> <mod_pdf> [-p 0] [-b "x0,y0,x1,y1"] [-o comparison.png] [--assert-absent "deleted phrase"] [--assert-present "preserved phrase"]
"""

import sys
import argparse
from pathlib import Path
import pymupdf as fitz
from PIL import Image, ImageDraw, ImageFont


def parse_bbox(bbox_str: str) -> list[float]:
    parts = [float(p.strip()) for p in bbox_str.split(",")]
    if len(parts) != 4:
        raise ValueError("BBox must be formatted as 'x0,y0,x1,y1'")
    return parts


def verify_and_compare(
    orig_path: str,
    mod_path: str,
    page_num: int = 0,
    bbox: list[float] | None = None,
    output_img: str = "crop_comparison.png",
    dpi: int = 300,
    assert_absent: list[str] | None = None,
    assert_present: list[str] | None = None,
):
    orig_file = Path(orig_path)
    mod_file = Path(mod_path)

    if not orig_file.is_file():
        print(f"Error: Original PDF '{orig_path}' not found.", file=sys.stderr)
        sys.exit(1)
    if not mod_file.is_file():
        print(f"Error: Modified PDF '{mod_path}' not found.", file=sys.stderr)
        sys.exit(1)

    doc_orig = fitz.open(str(orig_file))
    doc_mod = fitz.open(str(mod_file))

    if page_num >= len(doc_orig) or page_num >= len(doc_mod):
        print(f"Error: Page {page_num} out of range.", file=sys.stderr)
        sys.exit(1)

    page_orig = doc_orig[page_num]
    page_mod = doc_mod[page_num]

    # --- 1. Text Assertions ---
    mod_text = page_mod.get_text()
    failures = []

    print("=" * 80)
    print("SURGICAL PDF VALIDATION REPORT")
    print(f"Comparing: {orig_file.name} -> {mod_file.name} (Page {page_num + 1})")
    print("=" * 80)

    if assert_absent:
        print("\n[ASSERTIONS: Phrases that MUST NOT exist in modified PDF]")
        for phrase in assert_absent:
            if phrase in mod_text:
                print(f"  ❌ FAILED: Found deleted text in modified PDF: \"{phrase}\"")
                failures.append(f"Absent phrase found: \"{phrase}\"")
            else:
                print(f"  ✅ PASSED: Successfully absent: \"{phrase}\"")

    if assert_present:
        print("\n[ASSERTIONS: Phrases that MUST be preserved in modified PDF]")
        for phrase in assert_present:
            if phrase not in mod_text:
                print(f"  ❌ FAILED: Missing preserved text in modified PDF: \"{phrase}\"")
                failures.append(f"Present phrase missing: \"{phrase}\"")
            else:
                print(f"  ✅ PASSED: Successfully preserved: \"{phrase}\"")

    # --- 2. High-Res Visual Crop Comparison ---
    if bbox:
        rect = fitz.Rect(bbox)
        # Render high-res pixmaps
        pix_orig = page_orig.get_pixmap(clip=rect, dpi=dpi)
        pix_mod = page_mod.get_pixmap(clip=rect, dpi=dpi)

        img_orig = Image.frombytes("RGB", [pix_orig.width, pix_orig.height], pix_orig.samples)
        img_mod = Image.frombytes("RGB", [pix_mod.width, pix_mod.height], pix_mod.samples)

        # Create side-by-side comparison canvas with labels
        header_height = 40
        divider_width = 10
        total_width = img_orig.width + divider_width + img_mod.width
        total_height = max(img_orig.height, img_mod.height) + header_height

        canvas = Image.new("RGB", (total_width, total_height), color=(240, 240, 240))
        draw = ImageDraw.Draw(canvas)

        # Paste crops
        canvas.paste(img_orig, (0, header_height))
        # Divider bar
        draw.rectangle([(img_orig.width, 0), (img_orig.width + divider_width, total_height)], fill=(200, 200, 200))
        canvas.paste(img_mod, (img_orig.width + divider_width, header_height))

        # Header labels
        draw.text((15, 10), f"ORIGINAL (clip: {bbox})", fill=(180, 0, 0))
        draw.text((img_orig.width + divider_width + 15, 10), "MODIFIED (Reflowed / Clean)", fill=(0, 140, 0))

        out_path = Path(output_img)
        canvas.save(out_path)
        print(f"\n[VISUAL COMPARISON] 300 DPI crop comparison saved to:\n  -> {out_path.resolve()}")

    print("-" * 80)
    if failures:
        print(f"❌ TEST SUITE FAILED with {len(failures)} assertion error(s).")
        sys.exit(1)
    else:
        print("✅ ALL ASSERTIONS PASSED. PDF modifications are surgically sound.")
        sys.exit(0)


def main():
    parser = argparse.ArgumentParser(description="Verify PDF text assertions and generate 300 DPI before/after crops.")
    parser.add_argument("original_pdf", help="Path to original PDF")
    parser.add_argument("modified_pdf", help="Path to modified PDF")
    parser.add_argument("-p", "--page", type=int, default=0, help="Page index (0-based, default 0)")
    parser.add_argument("-b", "--bbox", type=str, default=None, help="Bounding box as 'x0,y0,x1,y1' in pt")
    parser.add_argument("-o", "--output", type=str, default="crop_comparison.png", help="Path for comparison image")
    parser.add_argument("--dpi", type=int, default=300, help="Rendering DPI (default: 300)")
    parser.add_argument("--assert-absent", action="append", default=[], help="Phrase that MUST be removed (can be repeated)")
    parser.add_argument("--assert-present", action="append", default=[], help="Phrase that MUST be present (can be repeated)")

    args = parser.parse_args()
    bbox = parse_bbox(args.bbox) if args.bbox else None
    verify_and_compare(
        args.original_pdf,
        args.modified_pdf,
        args.page,
        bbox,
        args.output,
        args.dpi,
        args.assert_absent,
        args.assert_present,
    )


if __name__ == "__main__":
    main()
