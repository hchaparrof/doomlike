"""Ejecutar una vez, después de los otros dos parches. Deja .bak3."""
import re
from pathlib import Path

s = Path("bestiario.py").read_text(encoding="utf-8")
original = s
for patron, nuevo in ((r'"langosta": Tipo\(.*?(?="bogavante": Tipo)', ""),
                      (r"\blangosta=\d+(, )?", ""),
                      (r'UNICOS = \("langosta", ', "UNICOS = ("),
                      (r'    _d\["voz"\] = tuple',
                       '    if _d.pop("unico", False):\n        UNICOS += (_n,)\n    _d["voz"] = tuple')):
    s, n = re.subn(patron, lambda m: nuevo, s, flags=re.S)
    if not n:
        raise SystemExit(f"bestiario.py: no coincide «{patron}». No se cambió nada.")
if '"bogavante",)' not in s and 'UNICOS = ("bogavante")' in s:
    s = s.replace('UNICOS = ("bogavante")', 'UNICOS = ("bogavante",)')
Path("bestiario.py.bak3").write_text(original, encoding="utf-8")
Path("bestiario.py").write_text(s, encoding="utf-8")
print("Listo")
