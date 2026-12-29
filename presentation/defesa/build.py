"""Exporta slides.html para slides_defesa.pdf (16:9) pelo Edge headless."""
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE / "slides_defesa.pdf"
EDGE = "C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe"

with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
    pdf = Path(tmp) / "slides.pdf"
    subprocess.run(
        [EDGE, "--headless", "--disable-gpu", f"--user-data-dir={tmp}/perfil",
         "--no-pdf-header-footer", "--virtual-time-budget=8000",
         f"--print-to-pdf={pdf}", (HERE / "slides.html").as_uri()],
        check=True, timeout=60, capture_output=True)
    if len(sys.argv) > 1:
        shutil.copyfile(pdf, sys.argv[1])
    try:
        shutil.copyfile(pdf, OUT)
    except PermissionError:
        sys.exit(f"{OUT.name} está aberto em outro programa: feche e repita.")
