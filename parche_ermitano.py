"""Ejecutar una vez, después de parche_bogavante.py. Deja .bak6."""
import re
from pathlib import Path

s = original = Path("bestiario.py").read_text(encoding="utf-8")
for patron in (r'"ermitano": Tipo\(.*?(?="(langosta|bogavante|jefe)": Tipo)', r"\bermitano=\d+(, )?"):
    s, n = re.subn(patron, "", s, flags=re.S)
    if not n:
        raise SystemExit(f"bestiario.py: no coincide «{patron}». No se cambió nada.")
Path("bestiario.py.bak6").write_text(original, encoding="utf-8")
Path("bestiario.py").write_text(s, encoding="utf-8")
print("Listo")
