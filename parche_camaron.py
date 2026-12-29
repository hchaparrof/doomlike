"""Ejecutar una vez, después de parche_langosta.py. Deja .bak4."""
import re
from pathlib import Path

CAMBIOS = {
    "bestiario.py": [(r'"camaron": Tipo\(.*?(?="pistola": Tipo)', ""), (r"\bcamaron=\d+(, )?", "")],
    "ver_enemigos.py": [(r'= "camaron", 0, "camina"', '= "pistola", 0, "camina"')],
}
textos = {}
for archivo, cambios in CAMBIOS.items():
    s = Path(archivo).read_text(encoding="utf-8")
    for patron, nuevo in cambios:
        s, n = re.subn(patron, lambda m: nuevo, s, flags=re.S)
        if not n:
            raise SystemExit(f"{archivo}: no coincide «{patron}». No se cambió nada.")
    textos[archivo] = s
for archivo, texto in textos.items():
    Path(archivo + ".bak4").write_bytes(Path(archivo).read_bytes())
    Path(archivo).write_text(texto, encoding="utf-8")
print("Listo")
