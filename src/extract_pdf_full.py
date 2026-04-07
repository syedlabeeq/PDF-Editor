"""
Full-Fidelity PDF Extractor
Extracts ALL content from a PDF — images, text with exact positions, fonts,
colors, and sizes — into a structured JSON file plus image assets.

Usage: python extract_pdf_full.py <pdf_file> [--output-dir <dir>]

Output:
  <dir>/content.json   — structured page data
  <dir>/images/         — extracted image files
"""

import sys
import json
import argparse
from pathlib import Path

try:
    import fitz  # PyMuPDF
except ImportError:
    print("Missing dependency. Install it with:\n  pip install PyMuPDF")
    sys.exit(1)


def extract_pdf_full(pdf_path: str, output_dir: str | None = None) -> str:
    """Extract full content from a PDF into a structured directory.

    Args:
        pdf_path: Path to the source PDF.
        output_dir: Directory to write extracted content. Defaults to <pdf_name>_extracted/.

    Returns:
        Path to the output directory.
    """
    src = Path(pdf_path)
    if not src.exists():
        raise FileNotFoundError(f"PDF not found: {pdf_path}")

    if output_dir is None:
        output_dir = str(src.stem) + "_extracted"

    out = Path(output_dir)
    img_dir = out / "images"
    img_dir.mkdir(parents=True, exist_ok=True)

    doc = fitz.open(str(src))
    document_data: dict = {
        "source": src.name,
        "page_count": len(doc),
        "pages": [],
    }

    # Track which xrefs we've already saved (images can be shared across pages)
    saved_images: dict[int, str] = {}

    for page_idx, page in enumerate(doc):
        page_num = page_idx + 1
        page_data: dict = {
            "page": page_num,
            "width": page.rect.width,
            "height": page.rect.height,
            "rotation": page.rotation,
            "mediabox": list(page.mediabox),
            "images": [],
            "text_blocks": [],
        }

        # --- Extract images with exact positions via get_image_info ---
        image_infos = page.get_image_info(xrefs=True)
        for img_info in image_infos:
            xref = img_info["xref"]
            bbox = img_info["bbox"]
            img_width = img_info["width"]
            img_height = img_info["height"]

            # Save the image file if not already saved
            if xref not in saved_images:
                try:
                    base_img = doc.extract_image(xref)
                    img_ext = base_img["ext"]
                    img_filename = f"xref_{xref}.{img_ext}"
                    img_path = img_dir / img_filename
                    img_path.write_bytes(base_img["image"])
                    saved_images[xref] = img_filename
                except Exception:
                    saved_images[xref] = None

            img_filename = saved_images.get(xref)

            page_data["images"].append({
                "filename": img_filename,
                "bbox": list(bbox),
                "width": img_width,
                "height": img_height,
            })

        # --- Extract text with full styling ---
        blocks = page.get_text("dict", flags=fitz.TEXT_PRESERVE_WHITESPACE)["blocks"]
        for block in blocks:
            if block["type"] != 0:
                continue

            block_data: dict = {
                "bbox": list(block["bbox"]),
                "lines": [],
            }

            for line in block["lines"]:
                line_data: dict = {
                    "bbox": list(line["bbox"]),
                    "wmode": line.get("wmode", 0),
                    "dir": list(line.get("dir", (1, 0))),
                    "spans": [],
                }

                for span in line["spans"]:
                    span_data = {
                        "text": span["text"],
                        "font": span["font"],
                        "size": span["size"],
                        "color": span["color"],
                        "bbox": list(span["bbox"]),
                        "flags": span.get("flags", 0),
                        "origin": list(span.get("origin", span["bbox"][:2])),
                    }
                    line_data["spans"].append(span_data)

                block_data["lines"].append(line_data)

            page_data["text_blocks"].append(block_data)

        # --- Extract drawings / vector graphics ---
        drawings = page.get_drawings()
        if drawings:
            page_data["drawings"] = []
            for d in drawings:
                drawing = {
                    "rect": list(d.get("rect", (0, 0, 0, 0))),
                    "fill": d.get("fill"),
                    "color": d.get("color"),
                    "width": d.get("width", 1),
                    "items": [],
                }
                for item in d.get("items", []):
                    # item is a tuple like ("l", Point, Point) or ("re", Rect) etc.
                    cmd = item[0]
                    if cmd == "l":  # line: ("l", Point1, Point2)
                        p1, p2 = item[1], item[2]
                        drawing["items"].append(["l", p1.x, p1.y, p2.x, p2.y])
                    elif cmd == "re":  # rect: ("re", Rect)
                        r = item[1]
                        drawing["items"].append(["re", r.x0, r.y0, r.x1, r.y1])
                    elif cmd == "c":  # curve: ("c", Point1, Point2, Point3, Point4)
                        pts = item[1:]
                        drawing["items"].append(["c"] + [coord for p in pts for coord in (p.x, p.y)])
                    # Skip other complex types
                page_data["drawings"].append(drawing)

        document_data["pages"].append(page_data)

    # Write the JSON
    json_path = out / "content.json"
    json_path.write_text(json.dumps(document_data, indent=2, ensure_ascii=False), encoding="utf-8")

    doc.close()
    print(f"Extracted to: {out}/")
    print(f"  {json_path}")
    print(f"  {len(list(img_dir.iterdir()))} image(s) in {img_dir}/")
    return str(out)


def main() -> None:
    parser = argparse.ArgumentParser(description="Extract full PDF content (images + positioned text).")
    parser.add_argument("pdf", help="Path to the PDF file")
    parser.add_argument("-o", "--output-dir", help="Output directory (default: <pdf>_extracted/)")
    args = parser.parse_args()

    extract_pdf_full(args.pdf, args.output_dir)


if __name__ == "__main__":
    main()
