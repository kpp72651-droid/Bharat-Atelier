# PyInstaller spec — Bharat Atelier 1.0.0
from PyInstaller.utils.hooks import collect_all
pymupdf_datas, pymupdf_binaries, pymupdf_hiddenimports = collect_all('fitz')
a = Analysis(['invoice_processor.py'], pathex=[], binaries=pymupdf_binaries,
             datas=pymupdf_datas, hiddenimports=pymupdf_hiddenimports,
             hookspath=[], hooksconfig={}, runtime_hooks=[], excludes=[],
             noarchive=False)
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, a.binaries, a.datas, [],
          name='BharatAtelier', debug=False, bootloader_ignore_signals=False,
          strip=False, upx=True, console=False)
