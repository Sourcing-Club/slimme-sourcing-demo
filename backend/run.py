"""Start de Slimme Sourcing API -> http://127.0.0.1:8000"""
from __future__ import annotations

import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
os.chdir(Path(__file__).resolve().parent)

import uvicorn  # noqa: E402

import config  # noqa: E402

if __name__ == "__main__":
    from sourcing import ai, bronnen, inloggen
    print("Slimme Sourcing")
    print(f"  API       : http://{config.API_HOST}:{config.API_PORT}/docs")
    print("  Frontend  : http://localhost:3000  (start apart met 'npm run dev' in frontend/)")
    print(f"  Inloggen  : {inloggen.status()['melding']}")
    keuze = ai.kies_aanbieder()
    print(f"  AI        : {keuze['label']}" + (f" - zoekplan {keuze['model_slim']} - kandidaten {keuze['model']}" if keuze["model"] else ""))
    if keuze.get("melding"):
        print(f"              {keuze['melding']}")
    for b in bronnen.alle().values():
        ok, melding = b.status()
        print(f"  {'+' if ok else '-'} {b.kort:<9}: {b.uitleg}" + (f"  [{melding}]" if melding else ""))
    print("Stoppen: Ctrl+C\n")
    uvicorn.run("sourcing.app:app", host=config.API_HOST, port=config.API_PORT, log_level="warning")
