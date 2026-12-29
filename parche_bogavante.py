"""Ejecutar una vez, después de parche_camaron.py. Deja .bak5."""
import re
from pathlib import Path

s = original = Path("bestiario.py").read_text(encoding="utf-8")
for patron, nuevo in ((r'"bogavante": Tipo\(.*?(?="jefe": Tipo)', ""),
                      (r"\bbogavante=\d+(, )?", ""),
                      (r'UNICOS = \("bogavante",?\)', "UNICOS = ()")):
    s, n = re.subn(patron, lambda m: nuevo, s, flags=re.S)
    if not n:
        raise SystemExit(f"bestiario.py: no coincide «{patron}». No se cambió nada.")
Path("bestiario.py.bak5").write_text(original, encoding="utf-8")
Path("bestiario.py").write_text(s, encoding="utf-8")
print("Listo")
