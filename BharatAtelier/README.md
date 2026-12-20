# Bharat Atelier Invoice Processor — v1.0.0

Windows desktop application for local invoice OCR and bookkeeping extraction.

## Install
Download and run `BharatAtelier-Setup-1.0.0.exe` from the GitHub Release. The installer is produced by the included Windows build workflow when the `v1.0.0` tag is published.

## Requirements
- Windows 10/11, 64-bit.
- Tesseract OCR installed locally. Default expected path: `C:\Program Files\Tesseract-OCR\tesseract.exe`.
- PDF support is bundled in the Windows executable through PyMuPDF.
- Ollama is optional and must be installed separately for local AI extraction. Default model: `qwen2.5:1.5b`.
- OCR language data must be installed for the selected languages. Set `tessdata_dir` in `config.json` if needed.

## Build installer locally
1. Install Python 3.12 or 3.13 (64-bit), Git, and Inno Setup 6.
2. Run `powershell -ExecutionPolicy Bypass -File .\build_windows.ps1`.
3. The installer will be written to `dist\BharatAtelier-Setup-1.0.0.exe`.

## Data and configuration
The app stores `config.json`, `invoices`, and `output` beside the installed executable. Do not install under a protected folder if Windows prevents writing; the default installer location is per-user LocalAppData.

## Important accounting limitations
This is an extraction/bookkeeping aid, not GST return software or a substitute for CA review. Verify all extracted fields against each original invoice. The ₹1.00 arithmetic tolerance is a warning threshold, not a statutory rounding rule. The application does not determine place of supply, select CGST/SGST/IGST, validate GSTINs online, decide ITC eligibility or reverse charge, determine HSN/SAC rates, or file returns. CSV is append-only; processing an invoice again can create a duplicate row.

## Privacy
Invoice OCR and optional Ollama extraction run locally. The app does not send invoice data to a cloud API.
