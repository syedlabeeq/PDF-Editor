# 📄 PDF Editor

A web-based PDF text editor that extracts, edits, and rebuilds PDFs with full fidelity — preserving fonts, images, vector drawings, and exact text positioning.

[![Python](https://img.shields.io/badge/python-3.12+-blue.svg)](https://www.python.org/downloads/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.100+-009688.svg)](https://fastapi.tiangolo.com/)
[![PyMuPDF](https://img.shields.io/badge/PyMuPDF-fitz-red.svg)](https://pymupdf.readthedocs.io/)

## 🎯 Features

- **Full Content Extraction**: Extracts text spans, images, and vector drawings with exact positions, fonts, sizes, and colors
- **Interactive Page Previews**: View high-resolution page previews with clickable bounding-box overlays on every text span
- **In-Browser Text Editing**: Select and edit any text span directly in the browser with a sidebar editor
- **Smart Text Fitting**: Auto-shrinks edited text that overflows its original bounding box
- **Lossless Rebuild**: Reconstructs the PDF preserving original layout, images, and vector graphics
- **Standalone CLI Tools**: Use the core extraction and rebuild modules independently without the web server
- **Zero Configuration**: No database, no API keys, no environment variables — just Python and a browser

## ⚡ Quick Start

```bash
# Clone and run
git clone <repository-url>
cd PDF-Editor

# One-command startup (creates venv, installs deps, starts server)
bash run.sh
```

Open `http://localhost:8000` in your browser and start editing PDFs.

### Manual Setup

```bash
# Create virtual environment
python3 -m venv .venv
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Set Python path and start the server
export PYTHONPATH="."
uvicorn backend.main:app --host 0.0.0.0 --port 8000 --reload
```

## 📖 Workflow

```
Upload PDF → Extract Content → Edit Text Spans → Rebuild PDF → Download
```

1. **Upload** a PDF through the web interface
2. **View** page previews with interactive text span overlays
3. **Click** any text span to select it for editing
4. **Edit** text in the sidebar — fit-check tells you if it overflows
5. **Rebuild** the PDF with your changes applied
6. **Download** the final edited PDF

## 🔌 API Reference

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/api/pdf/extract` | Upload a PDF file and extract its content |
| `GET` | `/api/pdf/job/{job_id}` | Get the extracted document state for a job |
| `PATCH` | `/api/pdf/job/{job_id}/text` | Apply text edits to extracted spans |
| `POST` | `/api/pdf/job/{job_id}/fit-check` | Check if edited text fits in the original bounding box |
| `POST` | `/api/pdf/job/{job_id}/rebuild` | Rebuild the PDF with applied edits |
| `GET` | `/api/pdf/job/{job_id}/download` | Download the rebuilt PDF |
| `GET` | `/api/pdf/preview/{job_id}/{page}` | Get a PNG preview of a specific page |
| `GET` | `/health` | Health check endpoint |

Interactive API docs are available at `http://localhost:8000/docs` (Swagger UI) or `http://localhost:8000/redoc`.

## 🖥️ CLI Usage

The core modules in `src/` can be used standalone without the web server:

```bash
# Extract all content from a PDF
python src/extract_pdf_full.py document.pdf -o output_dir/

# Rebuild a PDF from extracted data
python src/rebuild_pdf.py output_dir/ -o rebuilt.pdf
```

## 🛠️ Tech Stack

| Layer | Technology |
|-------|------------|
| **Language** | Python 3.12 |
| **Web Framework** | FastAPI |
| **ASGI Server** | Uvicorn (with hot-reload) |
| **PDF Processing** | PyMuPDF (fitz) |
| **Data Validation** | Pydantic v2 |
| **Frontend** | Vanilla HTML + CSS + JavaScript (no build step) |

## 📁 Project Structure

```
PDF-Editor-v0.1/
├── run.sh                  # One-command startup script
├── requirements.txt        # Python dependencies
├── frontend/
│   └── index.html          # Single-page web UI (self-contained)
├── backend/
│   ├── main.py             # FastAPI app, middleware, static mounts
│   ├── schemas.py          # Pydantic request/response models
│   ├── api/
│   │   └── pdf.py          # API route definitions
│   ├── services/
│   │   ├── extract.py      # PDF extraction service
│   │   ├── rebuild.py      # PDF rebuild service
│   │   └── jobs.py         # Job lifecycle management
│   └── utils/
│       └── file_utils.py   # File system utilities
├── src/
│   ├── extract_pdf_full.py # Core PDF content extractor
│   └── rebuild_pdf.py      # Core PDF rebuilder
└── jobs/                   # Runtime temp directory for uploads
```

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Make your changes
4. Commit and push to your branch
5. Open a Pull Request

## 📋 Requirements

- Python 3.12+
- A modern web browser

All Python dependencies are installed automatically via `run.sh` or `pip install -r requirements.txt`:

- `fastapi` — Web framework
- `uvicorn[standard]` — ASGI server
- `python-multipart` — File upload support
- `pydantic` — Data validation
- `PyMuPDF` — PDF processing

---

<p align="center">
  Made with ❤️ for hassle-free PDF editing
</p>
