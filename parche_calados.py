"""Conecta las paredes caladas nuevas.   python parche_calados.py
Una sola vez, después de parche_agacharse.py. Necesita calados.wgsl en la carpeta."""
from pathlib import Path

AQUI = Path(__file__).parent
CHOQUE = ("        if (w.info.z > 0.5 && calado(dot(u.pos + h.x * rayo, "
          "normalize(w.seg.zw - w.seg.xy)), z)) { continue; }\n")

# archivo: [(texto viejo, texto nuevo, veces que debe aparecer)]
CAMBIOS = {
    "shaders.wgsl": [
        ("let macizo = wall.info.x < -1.5;            // coral macizo\n",
         "let fino = wall.info.x < -50.0;             // deja ver por detrás\n"
         "        let macizo = wall.info.x < -1.5 && !fino;   // coral macizo\n", 1),
        ("if (y <= 0.0) { continue; }", "if (y <= 0.0 || fino) { continue; }", 1),
        ("if (wall.info.z > 0.5 && hueco(along, z))", "if (!fino && wall.info.z > 0.5 && hueco(along, z))", 1),
        ("        if (macizo) {\n            let shift",
         "        if (fino) {\n"
         "            let c = calado_color(u32(-wall.info.x - 100.0), vec2f(along, z / alto), u.time);\n"
         "            if (c.a < 0.5) { continue; }\n"
         "            s = Surface(c.rgb, 0.0);\n"
         "        } else if (macizo) {\n            let shift", 1),
    ],
    "particulas.wgsl": [
        (CHOQUE, "        if (w.info.z > 0.5 && agujero(w.info, dot(u.pos + h.x * rayo, "
                 "normalize(w.seg.zw - w.seg.xy)), z)) { continue; }\n", 2),
        ("// Distancia a la primera pared opaca en ese píxel\n",
         "fn agujero(info: vec4f, along: f32, z: f32) -> bool {\n"
         "    if (info.x < -50.0) {\n"
         "        return calado_color(u32(-info.x - 100.0), vec2f(along, z / info.w), u.time).a < 0.5;\n"
         "    }\n    return calado(along, z);\n}\n\n"
         "// Distancia a la primera pared opaca en ese píxel\n", 1),
    ],
    "particulas.py": [
        ('code = (Path(__file__).parent / "particulas.wgsl").read_text(encoding="utf-8")',
         'code = "".join((Path(__file__).parent / n).read_text(encoding="utf-8")\n'
         '                       for n in ("particulas.wgsl", "calados.wgsl"))', 1),
    ],
    "gpu.py": [
        ("OVERLAY = 230\n",
         'OVERLAY = 230\nCALADOS = {f"calado_{n}": i for i, n in enumerate(\n'
         '    ("fuego", "tubos", "hojas", "abanico", "anemona", "red", "jarcia"))}\n', 1),
        ('"corales.wgsl"))', '"corales.wgsl", "calados.wgsl"))', 1),
        ("- set(CORALES))", "- set(CORALES) - set(CALADOS))", 1),
        ("[[-2 - CORALES[m]", "[[-100 - CALADOS[m] if m in CALADOS else -2 - CORALES[m]", 1),
        ('{"coral": 1, "vacio": 2}.get(m, 0)', '1 if m in CALADOS else {"coral": 1, "vacio": 2}.get(m, 0)', 1),
    ],
    "partida.py": [
        ('                    e.set("data-material", "coral")\n',
         '''                    tipo, alto = azar.choice((("", 1.0), ("fuego", 0.8), ("tubos", 0.8), ("hojas", 0.7),
                                              ("abanico", 1.0), ("anemona", 0.45), ("red", 1.0),
                                              ("jarcia", 1.0)))
                    e.set("data-material", f"calado_{tipo}" if tipo else "coral")
                    e.set("data-height", str(alto))
''', 1),
    ],
}


def main():
    listos = {}
    for nombre, cambios in CAMBIOS.items():
        texto = (AQUI / nombre).read_text(encoding="utf-8")
        for viejo, nuevo, veces in cambios:
            if texto.count(viejo) != veces:
                raise SystemExit(f"{nombre}: esperaba {veces} de {viejo!r}; no se cambió nada")
            texto = texto.replace(viejo, nuevo)
        listos[nombre] = texto
    for nombre, texto in listos.items():
        (AQUI / nombre).write_text(texto, encoding="utf-8")
    archivo = AQUI / "DISENO.md"
    doc = archivo.read_text(encoding="utf-8")
    marca = "- `coral`: pared calada."
    if marca in doc:
        doc = doc.replace(marca, """- `calado_fuego`, `calado_tubos`, `calado_hojas`, `calado_abanico`, `calado_anemona`,
  `calado_red`, `calado_jarcia`: paredes que dejan ver por detrás (`calados.wgsl`, lo usan la
  escena y las partículas). El dibujo se ajusta a `data-height`; no tienen tapa. Como `coral`,
  bloquean paso, balas y vista si llegan a la altura del ojo. Cuentan en las 4 capas.
""" + marca, 1)
        archivo.write_text(doc, encoding="utf-8")
    else:
        print("DISENO.md: no encontré la lista de materiales")
    print("Listo")


if __name__ == "__main__":
    main()
