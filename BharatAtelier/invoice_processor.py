#!/usr/bin/env python3
"""
Bharat Atelier Invoice Processor
Local-first OCR + optional Ollama extraction + deterministic GST checks.
No invoice data is sent to a cloud service.
"""
from __future__ import annotations

import csv
import json
import re
import shutil
import subprocess
import sys
import urllib.request
import urllib.error
from datetime import datetime
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

APP_DIR = Path(__file__).resolve().parent
INVOICE_DIR = APP_DIR / "invoices"
OUTPUT_DIR = APP_DIR / "output"
CSV_FILE = OUTPUT_DIR / "invoice_register.csv"
JSONL_FILE = OUTPUT_DIR / "invoice_records.jsonl"
CONFIG_FILE = APP_DIR / "config.json"

DEFAULT_CONFIG = {
    "tesseract_cmd": "tesseract",
    "tessdata_dir": str(Path.home() / "AppData/Local/BharatAtelier/tessdata"),
    "languages": "eng+hin",
    "ollama_url": "http://localhost:11434",
    "ollama_model": "qwen2.5:1.5b",
    "use_ollama": True
}

FIELDS = [
    "invoice_number", "invoice_date", "supplier_name", "supplier_gstin",
    "buyer_name", "buyer_gstin", "place_of_supply", "taxable_value",
    "gst_rate", "cgst", "sgst", "igst", "gst_amount", "invoice_total",
    "source_file", "processed_at", "review_status", "review_notes"
]

def load_config():
    cfg = DEFAULT_CONFIG.copy()
    if CONFIG_FILE.exists():
        try:
            cfg.update(json.loads(CONFIG_FILE.read_text(encoding="utf-8")))
        except Exception:
            pass
    return cfg

CONFIG = load_config()
INVOICE_DIR.mkdir(exist_ok=True)
OUTPUT_DIR.mkdir(exist_ok=True)

def dec(value):
    if value is None:
        return None
    if isinstance(value, (int, float, Decimal)):
        return Decimal(str(value))
    s = str(value).replace(",", "").replace("₹", "").replace("Rs.", "").strip()
    m = re.search(r"-?\d+(?:\.\d{1,2})?", s)
    return Decimal(m.group(0)) if m else None

def money(value):
    if value is None:
        return ""
    return str(value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))

def run_ocr(path: Path) -> str:
    cmd = CONFIG.get("tesseract_cmd", "tesseract")
    tessdata = Path(CONFIG.get("tessdata_dir", ""))
    langs = CONFIG.get("languages", "eng")
    suffix = path.suffix.lower()
    if suffix == ".pdf":
        try:
            import fitz  # PyMuPDF, optional dependency for PDF rasterization
        except ImportError:
            raise RuntimeError(
                "PDF support needs PyMuPDF. Install it with:\n"
                "python -m pip install pymupdf\n"
                "Then restart this application."
            )
        doc = fitz.open(path)
        texts = []
        for page_no, page in enumerate(doc, start=1):
            pix = page.get_pixmap(matrix=fitz.Matrix(2, 2), alpha=False)
            image_path = OUTPUT_DIR / f"_pdfpage_{path.stem}_{page_no}.png"
            pix.save(image_path)
            try:
                texts.append(_tesseract(image_path, cmd, tessdata, langs))
            finally:
                image_path.unlink(missing_ok=True)
        return "\n\n".join(texts)
    return _tesseract(path, cmd, tessdata, langs)

def _tesseract(path, cmd, tessdata, langs):
    exe = shutil.which(cmd) or (cmd if Path(cmd).exists() else None)
    if not exe:
        raise RuntimeError("Tesseract was not found. Check config.json or add it to PATH.")
    args = [str(exe), str(path), "stdout", "-l", langs, "--oem", "1", "--psm", "3"]
    if tessdata.exists():
        args += ["--tessdata-dir", str(tessdata)]
    p = subprocess.run(args, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if p.returncode != 0:
        raise RuntimeError((p.stderr or "Tesseract OCR failed").strip())
    return p.stdout.strip()

def ollama_extract(text):
    prompt = """Extract invoice fields from the OCR text. Return only a JSON object.
Use null when a field is absent; do not guess. Numeric values must be numbers.
Keys: invoice_number, invoice_date, supplier_name, supplier_gstin, buyer_name,
buyer_gstin, place_of_supply, taxable_value, gst_rate, cgst, sgst, igst,
gst_amount, invoice_total.
Do not calculate missing amounts. Keep GSTIN as text.
OCR TEXT:
""" + text[:14000]
    payload = {
        "model": CONFIG.get("ollama_model", "qwen2.5:1.5b"),
        "prompt": prompt,
        "format": "json",
        "stream": False,
        "options": {"temperature": 0}
    }
    req = urllib.request.Request(
        CONFIG.get("ollama_url", "http://localhost:11434").rstrip("/") + "/api/generate",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST"
    )
    with urllib.request.urlopen(req, timeout=180) as response:
        body = json.loads(response.read().decode("utf-8"))
    data = json.loads(body["response"])
    if not isinstance(data, dict):
        raise ValueError("Model response was not a JSON object")
    return data

def regex_fallback(text):
    def find(pattern):
        m = re.search(pattern, text, re.I)
        return m.group(1).strip() if m else None
    return {
        "invoice_number": find(r"(?:invoice\s*(?:no|number)|bill\s*no)\s*[:#-]?\s*([A-Z0-9/-]+)"),
        "invoice_date": find(r"(?:invoice\s*date|date)\s*[:#-]?\s*([0-9./-]{6,10})"),
        "supplier_gstin": find(r"\b([0-9]{2}[A-Z]{5}[0-9]{4}[A-Z][1-9A-Z]Z[0-9A-Z])\b"),
        "taxable_value": find(r"(?:taxable\s*(?:value|amount)|sub\s*total)\s*[:₹ ]*\s*([0-9,]+(?:\.\d{1,2})?)"),
        "gst_rate": find(r"\b(3|5|12|18|28)\s*%"),
        "gst_amount": find(r"(?:total\s*gst|gst\s*amount)\s*[:₹ ]*\s*([0-9,]+(?:\.\d{1,2})?)"),
        "invoice_total": find(r"(?:grand\s*total|invoice\s*total|total\s*amount|net\s*payable)\s*[:₹ ]*\s*([0-9,]+(?:\.\d{1,2})?)"),
    }

def process_invoice(path: Path):
    text = run_ocr(path)
    if not text.strip():
        raise RuntimeError("OCR returned no readable text.")
    ai_error = ""
    data = {}
    if CONFIG.get("use_ollama", True):
        try:
            data = ollama_extract(text)
        except Exception as exc:
            ai_error = str(exc)
    if not data:
        data = regex_fallback(text)
    # Fill only missing fields from conservative regex extraction.
    fallback = regex_fallback(text)
    for key, value in fallback.items():
        if data.get(key) in (None, "") and value not in (None, ""):
            data[key] = value

    taxable = dec(data.get("taxable_value"))
    rate = dec(data.get("gst_rate"))
    cgst, sgst, igst = dec(data.get("cgst")), dec(data.get("sgst")), dec(data.get("igst"))
    gst_amount = dec(data.get("gst_amount"))
    total = dec(data.get("invoice_total"))
    notes = []
    status = "REVIEW REQUIRED"

    if taxable is None:
        notes.append("Taxable value not confidently extracted.")
    if total is None:
        notes.append("Invoice total not confidently extracted.")
    if rate is None:
        notes.append("GST rate not confidently extracted.")
    if gst_amount is None and cgst is not None and sgst is not None:
        gst_amount = cgst + sgst
    if gst_amount is None and igst is not None:
        gst_amount = igst

    if taxable is not None and rate is not None and gst_amount is not None:
        expected = (taxable * rate / Decimal("100")).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        if abs(expected - gst_amount) > Decimal("1.00"):
            notes.append(f"GST mismatch: calculated {money(expected)}, extracted {money(gst_amount)}.")
        else:
            notes.append("GST arithmetic agrees within ₹1.00 tolerance.")
    if taxable is not None and gst_amount is not None and total is not None:
        expected_total = (taxable + gst_amount).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        if abs(expected_total - total) > Decimal("1.00"):
            notes.append(f"Total mismatch: taxable + GST = {money(expected_total)}.")
        else:
            notes.append("Invoice total agrees within ₹1.00 tolerance.")
    if ai_error:
        notes.append("Ollama unavailable; regex fallback used: " + ai_error[:180])
    if not notes or all("agrees" in n for n in notes):
        status = "CHECKS PASSED - HUMAN APPROVAL PENDING"

    record = {k: data.get(k) for k in FIELDS}
    record.update({
        "taxable_value": money(taxable) if taxable is not None else "",
        "gst_rate": str(rate) if rate is not None else "",
        "cgst": money(cgst) if cgst is not None else "",
        "sgst": money(sgst) if sgst is not None else "",
        "igst": money(igst) if igst is not None else "",
        "gst_amount": money(gst_amount) if gst_amount is not None else "",
        "invoice_total": money(total) if total is not None else "",
        "source_file": str(path),
        "processed_at": datetime.now().isoformat(timespec="seconds"),
        "review_status": status,
        "review_notes": " | ".join(notes),
    })
    record["_ocr_text"] = text
    return record

def save_record(record):
    clean = {k: record.get(k, "") for k in FIELDS}
    exists = CSV_FILE.exists()
    with CSV_FILE.open("a", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        if not exists:
            writer.writeheader()
        writer.writerow(clean)
    with JSONL_FILE.open("a", encoding="utf-8") as f:
        f.write(json.dumps(clean, ensure_ascii=False) + "\n")

class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Bharat Atelier — Invoice Processor")
        self.geometry("1050x700")
        self.minsize(850, 560)
        self.files = []
        self.records = []
        self._build()

    def _build(self):
        top = ttk.Frame(self, padding=12)
        top.pack(fill="x")
        ttk.Label(top, text="Bharat Atelier Invoice Processor", font=("Segoe UI", 18, "bold")).pack(anchor="w")
        ttk.Label(top, text="Local OCR • Ollama extraction • deterministic GST checks • CSV register").pack(anchor="w", pady=(2, 8))
        bar = ttk.Frame(top)
        bar.pack(fill="x")
        ttk.Button(bar, text="Add JPG / PNG / PDF", command=self.add_files).pack(side="left")
        ttk.Button(bar, text="Process selected files", command=self.process).pack(side="left", padx=8)
        ttk.Button(bar, text="Open output folder", command=self.open_output).pack(side="left")
        ttk.Button(bar, text="Save OCR text for selected", command=self.save_ocr).pack(side="left", padx=8)

        self.file_list = tk.Listbox(self, height=5, selectmode=tk.EXTENDED)
        self.file_list.pack(fill="x", padx=12, pady=(0, 8))
        self.status = tk.StringVar(value="Ready. Add invoice images or PDFs.")
        ttk.Label(self, textvariable=self.status).pack(anchor="w", padx=12)
        self.table = ttk.Treeview(self, columns=("invoice", "supplier", "taxable", "rate", "gst", "total", "status"), show="headings")
        headings = [("invoice","Invoice No."),("supplier","Supplier"),("taxable","Taxable ₹"),("rate","GST %"),("gst","GST ₹"),("total","Total ₹"),("status","Review status")]
        for col, title in headings:
            self.table.heading(col, text=title)
            self.table.column(col, width=130 if col != "status" else 230, anchor="w")
        self.table.pack(fill="both", expand=True, padx=12, pady=8)
        self.details = tk.Text(self, height=9, wrap="word")
        self.details.pack(fill="both", expand=False, padx=12, pady=(0, 12))
        self.table.bind("<<TreeviewSelect>>", self.show_details)

    def add_files(self):
        paths = filedialog.askopenfilenames(
            title="Select invoices",
            filetypes=[("Invoice files", "*.jpg *.jpeg *.png *.pdf"), ("All files", "*.*")]
        )
        for p in paths:
            if p not in self.files:
                self.files.append(p)
                self.file_list.insert("end", p)
        self.status.set(f"{len(self.files)} file(s) queued.")

    def process(self):
        if not self.files:
            messagebox.showinfo("No files", "Add at least one JPG, PNG or PDF invoice.")
            return
        done = 0
        for raw in self.files:
            path = Path(raw)
            try:
                rec = process_invoice(path)
                save_record(rec)
                self.records.append(rec)
                self.table.insert("", "end", values=(
                    rec.get("invoice_number") or "",
                    rec.get("supplier_name") or "",
                    rec.get("taxable_value", ""),
                    rec.get("gst_rate", ""),
                    rec.get("gst_amount", ""),
                    rec.get("invoice_total", ""),
                    rec.get("review_status", "")
                ))
                done += 1
            except Exception as exc:
                messagebox.showerror("Processing failed", f"{path.name}\n\n{exc}")
        self.status.set(f"Processed {done}/{len(self.files)} file(s). Register: {CSV_FILE}")

    def show_details(self, _event=None):
        sel = self.table.selection()
        if not sel:
            return
        idx = self.table.index(sel[0])
        rec = self.records[idx]
        display = {k: v for k, v in rec.items() if k != "_ocr_text"}
        self.details.delete("1.0", "end")
        self.details.insert("1.0", json.dumps(display, indent=2, ensure_ascii=False) + "\n\nOCR TEXT:\n" + rec.get("_ocr_text", ""))

    def save_ocr(self):
        sel = self.table.selection()
        if not sel:
            messagebox.showinfo("Select a record", "Select a processed invoice row first.")
            return
        idx = self.table.index(sel[0])
        rec = self.records[idx]
        target = filedialog.asksaveasfilename(
            defaultextension=".txt", initialfile=Path(rec["source_file"]).stem + "_ocr.txt",
            filetypes=[("Text files", "*.txt")]
        )
        if target:
            Path(target).write_text(rec.get("_ocr_text", ""), encoding="utf-8")
            self.status.set(f"OCR text saved: {target}")

    def open_output(self):
        try:
            if sys.platform == "win32":
                os_start = ["explorer", str(OUTPUT_DIR)]
            elif sys.platform == "darwin":
                os_start = ["open", str(OUTPUT_DIR)]
            else:
                os_start = ["xdg-open", str(OUTPUT_DIR)]
            subprocess.Popen(os_start)
        except Exception as exc:
            messagebox.showerror("Cannot open folder", str(exc))

if __name__ == "__main__":
    App().mainloop()
