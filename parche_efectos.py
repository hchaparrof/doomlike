"""Ejecutar una vez, después de parche_marioneta.py. Deja .bak2."""
from pathlib import Path

CAMBIOS = {
    "sprites.py": ('1024 * s.get("material", 0), s["glow"]',
                   '256 * s.get("material", 0) + 1024 * s.get("efecto", 0)\n'
                   '             + 262144 * round(63 * s.get("valor", 0)), s["glow"]'),
    "juego.py": ('            elif key == "f":',
                 '            elif key == "r":\n'
                 '                from marioneta import compilar_efectos\n'
                 '                compilar_efectos()      # antes de que Game recargue los shaders\n'
                 '            elif key == "f":'),
}
textos = {}
for nombre, (viejo, nuevo) in CAMBIOS.items():
    texto = Path(nombre).read_text(encoding="utf-8")
    if texto.count(viejo) != 1:
        raise SystemExit(f"{nombre}: no coincide. No se cambió nada.")
    textos[nombre] = texto.replace(viejo, nuevo)
for nombre, texto in textos.items():
    Path(nombre + ".bak2").write_bytes(Path(nombre).read_bytes())
    Path(nombre).write_text(texto, encoding="utf-8")
print("Listo")
