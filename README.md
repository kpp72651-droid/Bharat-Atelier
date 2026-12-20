# Bharat Atelier

**Version:** 1.0.0  
**Platform:** Windows desktop  
**Privacy:** Local-first processing; invoice files and OCR text stay on the user's computer.

Bharat Atelier Invoice Processor is a desktop bookkeeping aid for JPG, JPEG, PNG and PDF invoices. It uses Tesseract OCR, optional local Ollama extraction, and deterministic decimal arithmetic checks for common GST totals.

## Features
- Import JPG, JPEG, PNG and PDF invoices.
- OCR using Tesseract; configure English, Hindi or other installed language packs.
- Optional local Ollama JSON extraction (default model: qwen2.5:1.5b).
- Deterministic GST arithmetic checks using Python Decimal.
- Reviewable extracted fields, OCR text inspection, CSV register and JSONL archive.
- No cloud OCR or hosted AI API.

## Requirements
- Windows 10/11
- Python 3.11 or newer (Tkinter included with standard Windows Python)
- Tesseract OCR with the required traineddata files
- Ollama and a locally installed model (optional)
- PyMuPDF for PDF page rasterization

## Quick start (PowerShell)
```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item config.example.json config.json
notepad config.json
python invoice_processor.py
```

Set `tesseract_cmd` to the full path to `tesseract.exe` and `tessdata_dir` to your tessdata folder. The default Ollama model is optional; set `use_ollama` to false to use conservative regex extraction only.

## Output
The application creates:
- `output/invoice_register.csv`
- `output/invoice_records.jsonl`

## Accounting and safety limitations
This is an extraction and bookkeeping aid, not GST return software and not a substitute for professional review. Verify every extracted field against the original invoice before posting. Arithmetic agreement does not establish tax correctness. The application does not determine place of supply, choose CGST/SGST/IGST, validate GSTINs online, decide input-tax-credit eligibility or reverse charge, determine HSN/SAC rates, or file returns. Missing information should remain blank rather than be guessed. Review all records before using them in accounting systems.

## Versioning
The canonical application version is stored in `VERSION`. Windows packages and GitHub releases must be built from the matching Git tag (for example, `v1.0.0`).
