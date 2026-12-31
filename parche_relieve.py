"""Paralaje de las paredes caladas.   python parche_relieve.py
Una sola vez, después de parche_calados.py y con el calados.wgsl nuevo."""
from pathlib import Path

AQUI = Path(__file__).parent
ESCENA = "            let c = calado_color(u32(-wall.info.x - 100.0), vec2f(along, z / alto), u.time);\n"
CHOQUE = "        if (w.info.z > 0.5 && agujero("

# archivo: (texto viejo, línea que va delante, veces)
CAMBIOS = {
    "shaders.wgsl": (ESCENA, "            cal_mirar(r, T, y / focal, alto);\n", 1),
    "particulas.wgsl": (CHOQUE, "        cal_mirar(rayo, normalize(w.seg.zw - w.seg.xy), "
                                "(u.ojo - z) / h.x, w.info.w);\n", 2),
}


def main():
    listos = {}
    for nombre, (ancla, linea, veces) in CAMBIOS.items():
        texto = (AQUI / nombre).read_text(encoding="utf-8")
        if "cal_mirar(" in texto:
            raise SystemExit("Ya está aplicado")
        if texto.count(ancla) != veces:
            raise SystemExit(f"{nombre}: esperaba {veces} de {ancla!r}; no se cambió nada")
        listos[nombre] = texto.replace(ancla, linea + ancla)
    for nombre, texto in listos.items():
        (AQUI / nombre).write_text(texto, encoding="utf-8")
    archivo = AQUI / "DISENO.md"
    doc = archivo.read_text(encoding="utf-8")
    marca = "- `coral`: pared calada."
    if marca in doc:
        archivo.write_text(doc.replace(marca, """- Estilo de las caladas: cada forma tiene relieve y normal (luz húmeda de los sprites), grano de
  textura y 2 o 3 planos superpuestos con paralaje (`cal_mirar` antes de `calado_color`).
  Un asset nuevo sigue esto; nada de siluetas de color plano.
""" + marca, 1), encoding="utf-8")
    else:
        print("DISENO.md: no encontré la lista de materiales")
    print("Listo")


if __name__ == "__main__":
    main()
