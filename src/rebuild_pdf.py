"""
Full-Fidelity PDF Rebuilder
Reconstructs a PDF from the structured JSON + images produced by extract_pdf_full.py.
Places images and text at their exact original positions with correct fonts/sizes/colors.

Usage: python rebuild_pdf.py <extracted_dir> [--output <output.pdf>]
"""

import sys
import json
import argparse
import math
from pathlib import Path

try:
    import fitz  # PyMuPDF
except ImportError:
    print("Missing dependency. Install it with:\n  pip install PyMuPDF")
    sys.exit(1)


# Map common PDF font names to available built-in fonts
FONT_MAP: dict[str, str] = {
    # Times variants
    "Times-New-Roman": "times-roman",
    "Times-New-Roman-Bold": "times-bold",
    "TimesNewRoman": "times-roman",
    "TimesNewRomanBold": "times-bold",
    "TimesNewRoman,Bold": "times-bold",
    "Times-Roman": "times-roman",
    "Times-Bold": "times-bold",
    "Times-Italic": "times-italic",
    "Times-BoldItalic": "times-bolditalic",
    # Arial / Helvetica variants
    "Arial": "helvetica",
    "Arial-Bold": "helvetica-bold",
    "ArialMT": "helvetica",
    "Arial-BoldMT": "helvetica-bold",
    "Arial-ItalicMT": "helvetica-oblique",
    "Helvetica": "helvetica",
    "Helvetica-Bold": "helvetica-bold",
    # Courier variants
    "Courier": "courier",
    "Courier-Bold": "courier-bold",
    "CourierNew": "courier",
    "Courier-New": "courier",
}


def resolve_font(font_name: str) -> str:
    """Map an extracted font name to a built-in PDF font."""
    if font_name in FONT_MAP:
        return FONT_MAP[font_name]

    lower = font_name.lower()
    if "bold" in lower and "italic" in lower:
        if "times" in lower:
            return "times-bolditalic"
        if "courier" in lower:
            return "courier-boldoblique"
        return "helvetica-boldoblique"
    if "bold" in lower:
        if "times" in lower:
            return "times-bold"
        if "courier" in lower:
            return "courier-bold"
        return "helvetica-bold"
    if "italic" in lower or "oblique" in lower:
        if "times" in lower:
            return "times-italic"
        if "courier" in lower:
            return "courier-oblique"
        return "helvetica-oblique"
    if "times" in lower:
        return "times-roman"
    if "courier" in lower:
        return "courier"

    # Default fallback
    return "helvetica"


def int_to_rgb(color_int: int) -> tuple[float, float, float]:
    """Convert an integer color (0xRRGGBB) to (r, g, b) floats 0-1."""
    r = ((color_int >> 16) & 0xFF) / 255.0
    g = ((color_int >> 8) & 0xFF) / 255.0
    b = (color_int & 0xFF) / 255.0
    return (r, g, b)


def normalize_direction(direction: list[float] | tuple[float, float] | None) -> tuple[float, float]:
    """Normalize a text direction vector."""
    if not direction or len(direction) < 2:
        return (1.0, 0.0)

    dx = float(direction[0])
    dy = float(direction[1])
    magnitude = math.hypot(dx, dy)
    if magnitude == 0:
        return (1.0, 0.0)
    return (dx / magnitude, dy / magnitude)


def direction_to_matrix(direction: tuple[float, float], origin: list[float]) -> fitz.Matrix:
    """Build a transform matrix for arbitrary text direction around the span origin."""
    dx, dy = direction
    return fitz.Matrix(dx, -dy, dy, dx, 0, 0)


def measure_text_length(text: str, font_name: str, font_size: float) -> float:
    """Measure text length for a built-in font, with a safe fallback."""
    try:
        return fitz.Font(font_name).text_length(text, fontsize=font_size)
    except Exception:
        return fitz.Font("helvetica").text_length(text, fontsize=font_size)


def fit_font_size(text: str, font_name: str, font_size: float, bbox: list[float], direction: tuple[float, float]) -> float:
    """Reduce font size when edited text would overflow the original span length."""
    if not text:
        return font_size

    span_width = abs(float(bbox[2]) - float(bbox[0]))
    span_height = abs(float(bbox[3]) - float(bbox[1]))
    available_length = span_height if abs(direction[1]) > abs(direction[0]) else span_width
    if available_length <= 0:
        return font_size

    fitted_size = float(font_size)
    min_size = max(4.0, float(font_size) * 0.45)
    while fitted_size > min_size and measure_text_length(text, font_name, fitted_size) > available_length:
        fitted_size -= 0.25
    return max(fitted_size, min_size)


def rebuild_pdf(extracted_dir: str, output_path: str | None = None) -> str:
    """Rebuild a PDF from extracted content.

    Args:
        extracted_dir: Path to the directory created by extract_pdf_full.py.
        output_path: Output PDF path. Defaults to <dir>/rebuilt.pdf.

    Returns:
        Path to the generated PDF.
    """
    base = Path(extracted_dir)
    json_path = base / "content.json"
    img_dir = base / "images"

    if not json_path.exists():
        raise FileNotFoundError(f"content.json not found in {extracted_dir}")

    data = json.loads(json_path.read_text(encoding="utf-8"))

    if output_path is None:
        output_path = str(base / "rebuilt.pdf")

    doc = fitz.open()

    for page_data in data["pages"]:
        mediabox = page_data.get("mediabox")
        width = mediabox[2] - mediabox[0] if mediabox and len(mediabox) == 4 else page_data["width"]
        height = mediabox[3] - mediabox[1] if mediabox and len(mediabox) == 4 else page_data["height"]
        page = doc.new_page(width=width, height=height)
        page.set_rotation(int(page_data.get("rotation", 0)))

        # --- Draw vector graphics / drawings ---
        if "drawings" in page_data:
            for drawing in page_data["drawings"]:
                shape = page.new_shape()
                fill_color = drawing.get("fill")
                stroke_color = drawing.get("color")
                line_width = drawing.get("width", 1)

                # Convert color lists to tuples
                if isinstance(fill_color, list):
                    fill_color = tuple(fill_color)
                if isinstance(stroke_color, list):
                    stroke_color = tuple(stroke_color)

                for item in drawing.get("items", []):
                    cmd = item[0] if item else ""
                    try:
                        if cmd == "l":  # line
                            p1 = fitz.Point(float(item[1]), float(item[2]))
                            p2 = fitz.Point(float(item[3]), float(item[4]))
                            shape.draw_line(p1, p2)
                        elif cmd == "re":  # rectangle
                            rect = fitz.Rect(
                                float(item[1]), float(item[2]),
                                float(item[3]), float(item[4])
                            )
                            shape.draw_rect(rect)
                    except (ValueError, IndexError):
                        continue  # skip items with unparseable coords

                try:
                    shape.finish(
                        color=stroke_color,
                        fill=fill_color,
                        width=line_width,
                    )
                    shape.commit()
                except Exception:
                    pass

        # --- Place images ---
        for img_entry in page_data.get("images", []):
            filename = img_entry.get("filename")
            if not filename:
                continue

            img_path = img_dir / filename
            if not img_path.exists():
                continue

            bbox = img_entry["bbox"]
            rect = fitz.Rect(bbox[0], bbox[1], bbox[2], bbox[3])

            try:
                page.insert_image(rect, filename=str(img_path))
            except Exception as e:
                print(f"  Warning: could not place image {filename}: {e}")

        # --- Place text ---
        for block in page_data.get("text_blocks", []):
            for line in block.get("lines", []):
                line_direction = normalize_direction(line.get("dir"))
                for span in line.get("spans", []):
                    text = span["text"]
                    if not text:
                        continue

                    font_name = resolve_font(span["font"])
                    span_direction = normalize_direction(span.get("line_dir") or line_direction)
                    font_size = fit_font_size(text, font_name, span["size"], span["bbox"], span_direction)
                    color_int = span["color"]
                    color = int_to_rgb(color_int)
                    origin = span.get("origin", span["bbox"][:2])
                    morph = (fitz.Point(origin[0], origin[1]), direction_to_matrix(span_direction, origin))

                    try:
                        page.insert_text(
                            (origin[0], origin[1]),
                            text,
                            fontname=font_name,
                            fontsize=font_size,
                            color=color,
                            render_mode=0,
                            morph=morph,
                        )
                    except Exception:
                        # Fallback: try with helvetica
                        try:
                            page.insert_text(
                                (origin[0], origin[1]),
                                text,
                                fontname="helvetica",
                                fontsize=font_size,
                                color=color,
                                render_mode=0,
                                morph=morph,
                            )
                        except Exception:
                            pass

    doc.save(output_path)
    doc.close()
    print(f"PDF rebuilt: {output_path}")
    return output_path


def main() -> None:
    parser = argparse.ArgumentParser(description="Rebuild a PDF from extracted content.")
    parser.add_argument("extracted_dir", help="Path to the extracted content directory")
    parser.add_argument("-o", "--output", help="Output PDF path (default: <dir>/rebuilt.pdf)")
    args = parser.parse_args()

    rebuild_pdf(args.extracted_dir, args.output)


if __name__ == "__main__":
    main()
