"""Conecta los objetos.   python parche_objetos.py   (una vez, tras parche_relieve.py; después crear_objetos.py)"""
from pathlib import Path

AQUI = Path(__file__).parent

# archivo: [(texto viejo, texto nuevo)]
CAMBIOS = {
    "svg_map.py": [
        ('        if kind == "cascada":',
         '        if kind == "objeto":              # piezas que se ven + contorno sólido invisible\n'
         '            piezas, borde, h = objetos.armar(\n'
         '                el.get("data-objeto", "balde"), world((float(el.get("cx", 0)), float(el.get("cy", 0)))),\n'
         '                math.radians(float(el.get("data-angle", 0))))\n'
         '            sprites.extend(piezas)\n'
         '            for a, b in zip(borde, borde[1:] + borde[:1]):\n'
         '                segments.append((a, b))\n'
         '                colors.append(color)\n'
         '                materials.append("solido")\n'
         '                alturas.append(h)\n'
         '            return\n'
         '        if kind == "cascada":'),
        ("import numpy as np\n", "import numpy as np\n\nimport objetos\n"),
    ],
    "gpu.py": [
        ('{"coral": 1, "vacio": 2}', '{"coral": 1, "vacio": 2, "solido": 2}'),
        ("- set(CALADOS))", '- set(CALADOS) - {"solido"})'),
    ],
    "particulas.py": [
        ('            if s["name"] == "lampara" and',
         '            if s["name"] == "obj_esponja_tubo" and np.linalg.norm(s["pos"] - viewer) < 8:\n'
         '                self._continuo(("esponja", i), "burbuja", s["pos"], 0.5, dt)\n'
         '            if s["name"] == "lampara" and'),
    ],
    "partida.py": [
        ("            arboles[sala.id] = arbol.getroot()\n",
         '''            if sala.tipo not in ("llave", "jefe"):            # un objeto en el sitio marcado
                for e in arbol.getroot().iter():
                    if e.get("data-kind") == "objeto":
                        e.set("class", "objeto")
                        e.set("data-objeto", azar.choice(("esponjas", "esponja_gigante", "balde",
                                                          "anfora", "ancla", "canon")))
                        e.set("data-angle", str(azar.randrange(360)))
            arboles[sala.id] = arbol.getroot()
'''),
    ],
}

DOC = """| Objeto | `circle class="objeto" data-objeto data-angle` | Piezas superpuestas y choque invisible |
"""


def main():
    listos = {}
    for nombre, cambios in CAMBIOS.items():
        texto = (AQUI / nombre).read_text(encoding="utf-8")
        for viejo, nuevo in cambios:
            if texto.count(viejo) != 1:
                raise SystemExit(f"{nombre}: no encuentro un único {viejo!r}; no se cambió nada")
            texto = texto.replace(viejo, nuevo)
        listos[nombre] = texto
    for nombre, texto in listos.items():
        (AQUI / nombre).write_text(texto, encoding="utf-8")
    archivo = AQUI / "DISENO.md"
    doc = archivo.read_text(encoding="utf-8")
    for viejo, nuevo in (
        ("| Sprite | `circle class=\"sprite\"", DOC + "| Sprite | `circle class=\"sprite\""),
        ("## 4. Pisos y salas", """### Objetos puntuales (`objetos.py`, `crear_objetos.py`)
- esponjas, esponja_gigante, balde, anfora, ancla, canon. Imagen 64×64 + `#n` (normales), material 1.
- El choque es un octágono de material `solido` (invisible; bloquea paso, y balas y vista según altura).
- `partida.py` pone uno por sala (no en llave ni jefe). Las esponjas de tubo sueltan burbujas.
- El shader recorre todos los sprites: cuidar el número de piezas (el cañón usa 13).

## 4. Pisos y salas"""),
    ):
        if viejo in doc:
            doc = doc.replace(viejo, nuevo, 1)
        else:
            print("DISENO.md: no encontré", repr(viejo))
    archivo.write_text(doc, encoding="utf-8")
    print("Listo. Ahora: python crear_objetos.py")


if __name__ == "__main__":
    main()
