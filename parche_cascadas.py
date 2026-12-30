"""Cascadas en los mapas y en las salas.   python parche_cascadas.py   (una vez, tras parche_agua.py)"""
from pathlib import Path

AQUI = Path(__file__).parent


def cambiar(texto, viejo, nuevo, nombre):
    if texto.count(viejo) != 1:
        raise SystemExit(f"{nombre}: no encuentro un único {viejo!r}; no se cambió nada")
    return texto.replace(viejo, nuevo)


def main():
    leer = lambda n: (AQUI / n).read_text(encoding="utf-8")
    svg, juego = leer("svg_map.py"), leer("juego.py")
    if "cascada" in svg:
        raise SystemExit("Ya está aplicado")
    for viejo, nuevo in (
        ("from dataclasses import dataclass\n", "from dataclasses import dataclass, field\n"),
        ("glow\n\n\ndef nums", "glow\n    cascadas: list = field(default_factory=list)   # (inicio, fin); no son paredes\n\n\ndef nums"),
        ("    player = None\n", "    player = None\n    cascadas = []\n"),
        ('        if kind == "zone":\n',
         '        if kind == "cascada":             # se atraviesa: no entra en los segmentos\n'
         '            for pts in shape_lines(tag, el, paso):\n'
         '                cascadas.extend((world(p), world(q)) for p, q in zip(pts, pts[1:]))\n'
         '            return\n        if kind == "zone":\n'),
        ("materials, sprites)\n", "materials, sprites, cascadas)\n"),
    ):
        svg = cambiar(svg, viejo, nuevo, "svg_map.py")
    linea = "        puntos = sitios(self.combate.malla, self.pos, len(bloques) + bool(krill), rng)\n"
    juego = cambiar(juego, linea, linea +
                    '        azar = random.Random(f"{self.partida.seed}-{self.odio.numero}-{i}-decorado")\n'
                    "        adornar(level, sitios(self.combate.malla, self.pos, 2, azar), self.pos, azar)\n",
                    "juego.py")
    juego = cambiar(juego, "from krill import Banco\n", "from krill import Banco\nfrom decorado import adornar\n", "juego.py")
    (AQUI / "svg_map.py").write_text(svg, encoding="utf-8")
    (AQUI / "juego.py").write_text(juego, encoding="utf-8")

    diseno = AQUI / "DISENO.md"
    doc = diseno.read_text(encoding="utf-8")
    for viejo, nuevo in (
        ("| Sprite | `circle class=\"sprite\"", "| Cascada | `line`, `polyline`... con `class=\"cascada\"` | Cortina de agua; se atraviesa (paso, balas, vista) |\n| Sprite | `circle class=\"sprite\""),
        ("- 8192 en GPU: 1536 de ambiente, 1152 de krill (3 bancos × 384) y 5504 en anillo para efectos.",
         "- 10496 en GPU: 1536 de ambiente, 1152 de krill, 768 de luz, 1536 de cascada y 5504 en anillo."),
        ("### Agua\n", """### Rayos de sol y cascadas
- Hueco: zona con `data-ceiling="cielo"` en una sala con otro techo. Las motas usan la elipse
  inscrita en su caja. `SOL` debe coincidir en `effects.wgsl` y `particulas.wgsl`.
- Cascada: cortina (`fs_cortina`), gotas y salpicaduras. Se dibujan hasta 4 huecos y 4 cascadas
  (las más cercanas). La cortina la tapan las paredes, no los sprites (tiñe también lo que está delante).
- `decorado.py` las pone al entrar por primera vez: hueco 40 %, cascada 35 %. El piso 1, a cielo
  abierto, no tiene huecos. Mapa de prueba: `python main.py maps/prueba_agua.svg`.

### Agua
"""),
        ("| `krill.py` |", "| `decorado.py` | Huecos de sol y cascadas en las salas |\n| `krill.py` |"),
    ):
        if viejo in doc:
            doc = doc.replace(viejo, nuevo, 1)
        else:
            print("DISENO.md: no encontré", repr(viejo[:50]))
    diseno.write_text(doc, encoding="utf-8")
    print("Listo")


if __name__ == "__main__":
    main()
